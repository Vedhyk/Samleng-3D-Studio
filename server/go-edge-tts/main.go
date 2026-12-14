package main

import (
	"bufio"
	"bytes"
	"context"
	"crypto/rand"
	"crypto/tls"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"encoding/xml"
	"flag"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	"time"

	"github.com/gorilla/websocket"
)

var (
	tlsSessionCache = tls.NewLRUClientSessionCache(128)
	fastNetDialer   = &net.Dialer{Timeout: 5 * time.Second, KeepAlive: 30 * time.Second}
)

const (
	defaultWSSBase = "wss://api.msedgeservices.com/tts/cognitiveservices/websocket/v1?Ocp-Apim-Subscription-Key=6A5AA1D4EAFF4E9FB37E23D68491D6F4"
	originHeader   = "chrome-extension://jdiccldimpdaibmpdkjnbmckianbfold"
	userAgent      = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36 Edg/143.0.0.0"
)

type ProxyPool struct {
	mu       sync.Mutex
	proxies  []string
	cursor   int
	cooldown map[string]time.Time
	strikes  map[string]int
}

func newProxyPool() *ProxyPool {
	raw := strings.TrimSpace(os.Getenv("EDGE_TTS_PROXIES"))
	var list []string
	if raw != "" {
		for _, part := range strings.FieldsFunc(raw, func(r rune) bool { return r == ',' || r == '\n' }) {
			if p := strings.TrimSpace(part); p != "" {
				list = append(list, p)
			}
		}
	} else {
		list = discoverWarpNodes()
		if len(list) == 0 && probeLocalGlider("127.0.0.1:8443") {
			list = []string{"http://127.0.0.1:8443"}
		}
	}
	return &ProxyPool{
		proxies:  list,
		cooldown: make(map[string]time.Time),
		strikes:  make(map[string]int),
	}
}

func discoverWarpNodes() []string {
	home, err := os.UserHomeDir()
	if err != nil {
		return nil
	}
	conf := filepath.Join(home, ".samleng-runtime", "warp-pool", "glider.conf")
	f, err := os.Open(conf)
	if err != nil {
		return nil
	}
	defer f.Close()
	var nodes []string
	scanner := bufio.NewScanner(f)
	for scanner.Scan() {
		line := strings.TrimSpace(scanner.Text())
		if !strings.HasPrefix(line, "forward=") {
			continue
		}
		rawURL := strings.TrimSpace(strings.TrimPrefix(line, "forward="))
		u, err := url.Parse(rawURL)
		if err != nil || u.Host == "" {
			continue
		}
		conn, err := net.DialTimeout("tcp", u.Host, 300*time.Millisecond)
		if err == nil {
			_ = conn.Close()
			nodes = append(nodes, rawURL)
		}
	}
	return nodes
}

func probeLocalGlider(addr string) bool {
	home, err := os.UserHomeDir()
	if err != nil {
		return false
	}
	conf := filepath.Join(home, ".samleng-runtime", "warp-pool", "glider.conf")
	if _, err := os.Stat(conf); err != nil {
		return false
	}
	conn, err := net.DialTimeout("tcp", addr, 800*time.Millisecond)
	if err != nil {
		return false
	}
	_ = conn.Close()
	return true
}

func (p *ProxyPool) Pick() string {
	p.mu.Lock()
	defer p.mu.Unlock()
	if len(p.proxies) == 0 {
		return ""
	}
	if len(p.proxies) == 1 {
		return p.proxies[0]
	}
	now := time.Now()
	for offset := 0; offset < len(p.proxies); offset++ {
		idx := (p.cursor + offset) % len(p.proxies)
		cand := p.proxies[idx]
		if until, ok := p.cooldown[cand]; !ok || !now.Before(until) {
			p.cursor = (idx + 1) % len(p.proxies)
			return cand
		}
	}
	cand := p.proxies[p.cursor]
	p.cursor = (p.cursor + 1) % len(p.proxies)
	return cand
}

func (p *ProxyPool) MarkFailed(proxy string) {
	if proxy == "" {
		return
	}
	p.mu.Lock()
	defer p.mu.Unlock()
	if len(p.proxies) <= 1 {
		return
	}
	s := p.strikes[proxy] + 1
	p.strikes[proxy] = s
	dur := min(10*time.Minute, 60*time.Second*time.Duration(1<<(s-1)))
	p.cooldown[proxy] = time.Now().Add(dur)
}

func (p *ProxyPool) MarkHealthy(proxy string) {
	if proxy == "" {
		return
	}
	p.mu.Lock()
	defer p.mu.Unlock()
	delete(p.strikes, proxy)
	delete(p.cooldown, proxy)
}

type SynthRequest struct {
	Text            string `json:"text"`
	Voice           string `json:"voice"`
	Rate            string `json:"rate"`
	Pitch           string `json:"pitch"`
	Volume          string `json:"volume"`
	Output          string `json:"output"`
	Boundary        string `json:"boundary"`
	SecMsGec        string `json:"secMsGec"`
	SecMsGecVersion string `json:"secMsGecVersion"`
	Muid            string `json:"muid"`
	Proxy           string `json:"proxy"`
}

type WordBoundary struct {
	Text       string  `json:"text"`
	OffsetMs   float64 `json:"offsetMs"`
	DurationMs float64 `json:"durationMs"`
}

type SynthResponse struct {
	OK             bool           `json:"ok"`
	Bytes          int            `json:"bytes"`
	WordBoundaries []WordBoundary `json:"wordBoundaries"`
	Proxy          string         `json:"proxy,omitempty"`
	Error          string         `json:"error,omitempty"`
}

func randomHex(nBytes int) string {
	b := make([]byte, nBytes)
	_, _ = rand.Read(b)
	return hex.EncodeToString(b)
}

func edgeDate() string {
	return time.Now().UTC().Format("Mon Jan 02 2006 15:04:05 GMT+0000 (Coordinated Universal Time)")
}

func escapeXML(s string) string {
	var buf bytes.Buffer
	_ = xml.EscapeText(&buf, []byte(s))
	return buf.String()
}

const maxMuxStreamsPerConn = 1

type inflightReq struct {
	audioBuf   bytes.Buffer
	boundaries []WordBoundary
	done       chan error
}

type muxWSConn struct {
	conn     *websocket.Conn
	writeMu  sync.Mutex
	mu       sync.Mutex
	inflight map[string]*inflightReq
	closed   bool
	lastUsed time.Time
}

type muxPool struct {
	mu    sync.Mutex
	conns map[string][]*muxWSConn
}

var globalMuxPool = &muxPool{conns: make(map[string][]*muxWSConn)}

func dialSOCKS5(ctx context.Context, proxyAddr, network, targetAddr string) (net.Conn, error) {
	c, err := fastNetDialer.DialContext(ctx, "tcp", proxyAddr)
	if err != nil {
		return nil, err
	}
	cleanup := func(e error) (net.Conn, error) {
		_ = c.Close()
		return nil, e
	}
	if _, err := c.Write([]byte{0x05, 0x01, 0x00}); err != nil {
		return cleanup(err)
	}
	var authResp [2]byte
	if _, err := io.ReadFull(c, authResp[:]); err != nil {
		return cleanup(err)
	}
	if authResp[0] != 0x05 || authResp[1] != 0x00 {
		return cleanup(fmt.Errorf("socks5 auth rejected"))
	}
	host, portStr, err := net.SplitHostPort(targetAddr)
	if err != nil {
		return cleanup(err)
	}
	port, err := strconv.Atoi(portStr)
	if err != nil || port < 1 || port > 65535 {
		return cleanup(fmt.Errorf("invalid target port %q", portStr))
	}
	if len(host) > 255 {
		return cleanup(fmt.Errorf("target host too long"))
	}
	req := make([]byte, 0, 7+len(host))
	req = append(req, 0x05, 0x01, 0x00, 0x03, byte(len(host)))
	req = append(req, host...)
	req = append(req, byte(port>>8), byte(port))
	if _, err := c.Write(req); err != nil {
		return cleanup(err)
	}
	var hdr [4]byte
	if _, err := io.ReadFull(c, hdr[:]); err != nil {
		return cleanup(err)
	}
	if hdr[1] != 0x00 {
		return cleanup(fmt.Errorf("socks5 connect failed code %d", hdr[1]))
	}
	var skip int
	switch hdr[3] {
	case 0x01:
		skip = 4 + 2
	case 0x04:
		skip = 16 + 2
	case 0x03:
		var l [1]byte
		if _, err := io.ReadFull(c, l[:]); err != nil {
			return cleanup(err)
		}
		skip = int(l[0]) + 2
	default:
		return cleanup(fmt.Errorf("socks5 unknown atyp %d", hdr[3]))
	}
	if _, err := io.ReadFull(c, make([]byte, skip)); err != nil {
		return cleanup(err)
	}
	return c, nil
}

func extractRequestID(hdr string) string {
	for _, line := range strings.Split(hdr, "\r\n") {
		if strings.HasPrefix(line, "X-RequestId:") {
			return strings.TrimSpace(strings.TrimPrefix(line, "X-RequestId:"))
		}
	}
	return ""
}

func (mc *muxWSConn) readLoop() {
	for {
		_ = mc.conn.SetReadDeadline(time.Now().Add(45 * time.Second))
		msgType, data, err := mc.conn.ReadMessage()
		if err != nil {
			mc.closeWithError(err)
			return
		}
		if msgType == websocket.TextMessage {
			idx := bytes.Index(data, []byte("\r\n\r\n"))
			if idx < 0 {
				continue
			}
			hdr := string(data[:idx])
			body := data[idx+4:]
			reqID := extractRequestID(hdr)
			if reqID == "" {
				continue
			}
			if strings.Contains(hdr, "Path:turn.end") {
				mc.mu.Lock()
				item := mc.inflight[reqID]
				delete(mc.inflight, reqID)
				mc.lastUsed = time.Now()
				mc.mu.Unlock()
				if item != nil {
					select {
					case item.done <- nil:
					default:
					}
				}
			} else if strings.Contains(hdr, "Path:audio.metadata") {
				var meta struct {
					Metadata []struct {
						Type string `json:"Type"`
						Data struct {
							Offset   float64 `json:"Offset"`
							Duration float64 `json:"Duration"`
							Text     struct {
								Text string `json:"Text"`
							} `json:"text"`
						} `json:"Data"`
					} `json:"Metadata"`
				}
				if json.Unmarshal(body, &meta) == nil {
					mc.mu.Lock()
					item := mc.inflight[reqID]
					if item != nil {
						for _, m := range meta.Metadata {
							if m.Type == "WordBoundary" || m.Type == "SentenceBoundary" {
								item.boundaries = append(item.boundaries, WordBoundary{
									Text:       m.Data.Text.Text,
									OffsetMs:   float64(int(m.Data.Offset/10000.0*100)) / 100.0,
									DurationMs: float64(int(m.Data.Duration/10000.0*100)) / 100.0,
								})
							}
						}
					}
					mc.mu.Unlock()
				}
			}
		} else if msgType == websocket.BinaryMessage {
			if len(data) < 2 {
				continue
			}
			headerLen := int(binary.BigEndian.Uint16(data[:2]))
			if len(data) < 2+headerLen {
				continue
			}
			hdr := string(data[2 : 2+headerLen])
			if strings.Contains(hdr, "Path:audio") {
				reqID := extractRequestID(hdr)
				if reqID == "" {
					continue
				}
				mc.mu.Lock()
				item := mc.inflight[reqID]
				if item != nil {
					item.audioBuf.Write(data[2+headerLen:])
				}
				mc.mu.Unlock()
			}
		}
	}
}

func (mc *muxWSConn) closeWithError(err error) {
	mc.mu.Lock()
	if mc.closed {
		mc.mu.Unlock()
		return
	}
	mc.closed = true
	pending := mc.inflight
	mc.inflight = make(map[string]*inflightReq)
	mc.mu.Unlock()
	_ = mc.conn.Close()
	for _, item := range pending {
		select {
		case item.done <- err:
		default:
		}
	}
}

func dialEdgeWS(req SynthRequest, proxyURL string) (*muxWSConn, error) {
	connID := randomHex(16)
	muid := req.Muid
	if muid == "" {
		muid = strings.ToUpper(randomHex(16))
	}
	wsURL := fmt.Sprintf("%s&ConnectionId=%s&Sec-MS-GEC=%s&Sec-MS-GEC-Version=%s",
		defaultWSSBase, connID, url.QueryEscape(req.SecMsGec), url.QueryEscape(req.SecMsGecVersion))

	dialer := websocket.Dialer{
		HandshakeTimeout:  8 * time.Second,
		EnableCompression: true,
		NetDialContext:    fastNetDialer.DialContext,
		TLSClientConfig:   &tls.Config{ClientSessionCache: tlsSessionCache},
	}
	if proxyURL != "" {
		parsed, err := url.Parse(proxyURL)
		if err != nil {
			return nil, fmt.Errorf("invalid proxy url: %w", err)
		}
		if parsed.Scheme == "socks5" || parsed.Scheme == "socks5h" {
			socksHost := parsed.Host
			dialer.NetDialContext = func(ctx context.Context, network, addr string) (net.Conn, error) {
				return dialSOCKS5(ctx, socksHost, network, addr)
			}
		} else {
			dialer.Proxy = http.ProxyURL(parsed)
		}
	}

	headers := http.Header{}
	headers.Set("Pragma", "no-cache")
	headers.Set("Cache-Control", "no-cache")
	headers.Set("Origin", originHeader)
	headers.Set("User-Agent", userAgent)
	headers.Set("Accept-Language", "en-US,en;q=0.9")
	headers.Set("Cookie", fmt.Sprintf("muid=%s;", muid))

	conn, resp, err := dialer.Dial(wsURL, headers)
	if err != nil {
		if resp != nil {
			return nil, fmt.Errorf("ws dial status %d: %w", resp.StatusCode, err)
		}
		return nil, err
	}
	wordBoundary := req.Boundary != "SentenceBoundary"
	wd, sq := "true", "false"
	if !wordBoundary {
		wd, sq = "false", "true"
	}
	cfgMsg := fmt.Sprintf(
		"X-Timestamp:%s\r\nContent-Type:application/json; charset=utf-8\r\nPath:speech.config\r\n\r\n"+
			`{"context":{"synthesis":{"audio":{"metadataoptions":{"sentenceBoundaryEnabled":"%s","wordBoundaryEnabled":"%s"},"outputFormat":"audio-24khz-48kbitrate-mono-mp3"}}}}`+"\r\n",
		edgeDate(), sq, wd,
	)
	if err := conn.WriteMessage(websocket.TextMessage, []byte(cfgMsg)); err != nil {
		_ = conn.Close()
		return nil, err
	}
	mc := &muxWSConn{
		conn:     conn,
		inflight: make(map[string]*inflightReq),
		lastUsed: time.Now(),
	}
	go mc.readLoop()
	return mc, nil
}

func (mp *muxPool) acquire(req SynthRequest, proxyURL string) (*muxWSConn, string, error) {
	key := proxyURL + "|" + req.Boundary
	mp.mu.Lock()
	list := mp.conns[key]
	var alive []*muxWSConn
	var picked *muxWSConn
	now := time.Now()
	for _, mc := range list {
		mc.mu.Lock()
		isClosed := mc.closed || (len(mc.inflight) == 0 && now.Sub(mc.lastUsed) > 40*time.Second)
		nInflight := len(mc.inflight)
		mc.mu.Unlock()
		if isClosed {
			mc.closeWithError(fmt.Errorf("idle connection expired"))
			continue
		}
		alive = append(alive, mc)
		if picked == nil && nInflight < maxMuxStreamsPerConn {
			picked = mc
		}
	}
	mp.conns[key] = alive
	mp.mu.Unlock()

	if picked != nil {
		return picked, key, nil
	}
	mc, err := dialEdgeWS(req, proxyURL)
	if err != nil {
		return nil, key, err
	}
	mp.mu.Lock()
	mp.conns[key] = append(mp.conns[key], mc)
	mp.mu.Unlock()
	return mc, key, nil
}

func runSSMLOnMux(mc *muxWSConn, req SynthRequest) (int, []WordBoundary, error) {
	reqID := randomHex(16)
	item := &inflightReq{done: make(chan error, 1)}

	mc.mu.Lock()
	if mc.closed {
		mc.mu.Unlock()
		return 0, nil, fmt.Errorf("websocket already closed")
	}
	mc.inflight[reqID] = item
	mc.mu.Unlock()

	rate := req.Rate
	if rate == "" {
		rate = "+0%"
	}
	pitch := req.Pitch
	if pitch == "" {
		pitch = "+0Hz"
	}
	vol := req.Volume
	if vol == "" {
		vol = "+0%"
	}
	ssml := fmt.Sprintf(
		"<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'>"+
			"<voice name='%s'><prosody pitch='%s' rate='%s' volume='%s'>%s</prosody></voice></speak>",
		escapeXML(req.Voice), escapeXML(pitch), escapeXML(rate), escapeXML(vol), escapeXML(req.Text),
	)
	ssmlMsg := fmt.Sprintf(
		"X-RequestId:%s\r\nContent-Type:application/ssml+xml\r\nX-Timestamp:%sZ\r\nPath:ssml\r\n\r\n%s",
		reqID, edgeDate(), ssml,
	)

	mc.writeMu.Lock()
	writeErr := mc.conn.WriteMessage(websocket.TextMessage, []byte(ssmlMsg))
	mc.writeMu.Unlock()
	if writeErr != nil {
		mc.mu.Lock()
		delete(mc.inflight, reqID)
		mc.mu.Unlock()
		return 0, nil, writeErr
	}

	select {
	case err := <-item.done:
		if err != nil {
			return 0, nil, err
		}
	case <-time.After(12 * time.Second):
		mc.mu.Lock()
		delete(mc.inflight, reqID)
		mc.mu.Unlock()
		return 0, nil, fmt.Errorf("edge-tts request timed out")
	}

	if item.audioBuf.Len() == 0 {
		return 0, nil, fmt.Errorf("No audio was received")
	}
	if err := os.MkdirAll(filepath.Dir(req.Output), 0o755); err != nil {
		return 0, nil, err
	}
	if err := os.WriteFile(req.Output, item.audioBuf.Bytes(), 0o644); err != nil {
		return 0, nil, err
	}
	return item.audioBuf.Len(), item.boundaries, nil
}

func synthesizeOnce(req SynthRequest, proxyURL string, pool *ProxyPool) (int, []WordBoundary, error) {
	if req.SecMsGec == "" || req.SecMsGecVersion == "" {
		return 0, nil, fmt.Errorf("secMsGec and secMsGecVersion are required")
	}
	var lastErr error
	currProxy := proxyURL
	for attempt := 0; attempt < 3; attempt++ {
		if attempt > 0 && pool != nil && req.Proxy == "" {
			if attempt == 2 && currProxy != "" {
				// Fall back to direct connection on final attempt if proxy is overloaded/timing out
				currProxy = ""
			} else {
				currProxy = pool.Pick()
			}
		}
		mc, _, err := globalMuxPool.acquire(req, currProxy)
		if err != nil {
			if pool != nil && currProxy != "" {
				pool.MarkFailed(currProxy)
			}
			lastErr = err
			continue
		}
		nBytes, boundaries, err := runSSMLOnMux(mc, req)
		if err == nil {
			if pool != nil && currProxy != "" {
				pool.MarkHealthy(currProxy)
			}
			return nBytes, boundaries, nil
		}
		if pool != nil && currProxy != "" {
			pool.MarkFailed(currProxy)
		}
		lastErr = err
	}
	return 0, nil, lastErr
}

func main() {
	addr := flag.String("addr", "127.0.0.1:18766", "listen address")
	flag.Parse()

	pool := newProxyPool()
	mux := http.NewServeMux()

	mux.HandleFunc("GET /health", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(w).Encode(map[string]any{
			"ok":      true,
			"service": "edge-tts-sidecar",
			"proxies": len(pool.proxies),
		})
	})

	mux.HandleFunc("POST /synthesize", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		var req SynthRequest
		if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
			w.WriteHeader(http.StatusBadRequest)
			_ = json.NewEncoder(w).Encode(SynthResponse{OK: false, Error: err.Error()})
			return
		}
		proxy := req.Proxy
		if proxy == "" {
			proxy = pool.Pick()
		}
		nBytes, boundaries, err := synthesizeOnce(req, proxy, pool)
		if err != nil {
			pool.MarkFailed(proxy)
			w.WriteHeader(http.StatusBadGateway)
			_ = json.NewEncoder(w).Encode(SynthResponse{OK: false, Proxy: proxy, Error: err.Error()})
			return
		}
		pool.MarkHealthy(proxy)
		_ = json.NewEncoder(w).Encode(SynthResponse{
			OK:             true,
			Bytes:          nBytes,
			WordBoundaries: boundaries,
			Proxy:          proxy,
		})
	})

	mux.HandleFunc("POST /synthesize-batch", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		var batchReq struct {
			Items       []SynthRequest `json:"items"`
			Concurrency int            `json:"concurrency"`
		}
		if err := json.NewDecoder(r.Body).Decode(&batchReq); err != nil {
			w.WriteHeader(http.StatusBadRequest)
			_ = json.NewEncoder(w).Encode(map[string]any{"ok": false, "error": err.Error()})
			return
		}
		conc := batchReq.Concurrency
		if conc <= 0 {
			conc = min(24, max(12, len(pool.proxies)*2))
		}
		maxBatchConc := max(12, len(pool.proxies)*3)
		if conc > maxBatchConc {
			conc = maxBatchConc
		}
		results := make([]SynthResponse, len(batchReq.Items))
		sem := make(chan struct{}, conc)
		var wg sync.WaitGroup
		for i, item := range batchReq.Items {
			wg.Add(1)
			go func(idx int, req SynthRequest) {
				defer wg.Done()
				sem <- struct{}{}
				defer func() { <-sem }()
				proxy := req.Proxy
				if proxy == "" {
					proxy = pool.Pick()
				}
				nBytes, boundaries, err := synthesizeOnce(req, proxy, pool)
				if err != nil {
					pool.MarkFailed(proxy)
					results[idx] = SynthResponse{OK: false, Proxy: proxy, Error: err.Error()}
					return
				}
				pool.MarkHealthy(proxy)
				results[idx] = SynthResponse{
					OK:             true,
					Bytes:          nBytes,
					WordBoundaries: boundaries,
					Proxy:          proxy,
				}
			}(i, item)
		}
		wg.Wait()
		_ = json.NewEncoder(w).Encode(map[string]any{"ok": true, "results": results})
	})

	srv := &http.Server{
		Addr:              *addr,
		Handler:           mux,
		ReadHeaderTimeout: 5 * time.Second,
	}
	log.Printf("edge-tts-sidecar listening on %s (proxies=%d)", *addr, len(pool.proxies))
	log.Fatal(srv.ListenAndServe())
}
