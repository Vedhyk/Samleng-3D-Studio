import fs from 'node:fs'
import path from 'node:path'
import {randomUUID} from 'node:crypto'
import {DEFAULT_COLIBRI_ORIGIN,DEFAULT_HYMT3_ORIGIN,DEFAULT_LITELLM_ORIGIN,discoverCodeCraftModels,generateText,NINEROUTER_ORIGIN,normalizeOpenAiOrigin} from './textProvider.js'
import {isHyMt3ModelPresent} from './hyMt3Service.js'
import {isAgyAcpAvailable} from './agyAcpService.js'
const pending=new Map()
function serialize(file,work) {const next=(pending.get(file) || Promise.resolve()).catch(()=>{}).then(work);pending.set(file,next);return next.finally(()=>{if(pending.get(file)===next)pending.delete(file)})}
export function writeEnvironment(envPath,values,env) {
 let content=fs.existsSync(envPath)?fs.readFileSync(envPath,'utf8'):''
 for(const [key,value] of Object.entries(values)) {const re=new RegExp(`^(?:export\\s+)?${key}\\s*=.*$`,'gm');if(re.test(content))content=content.replace(re,()=>`${key}=${value}`);else content+=(content && !content.endsWith('\n')?'\n':'')+`${key}=${value}\n`}
 const temp=path.join(path.dirname(envPath),`.provider-${randomUUID()}.tmp`)
 try {fs.writeFileSync(temp,content,{mode:0o600,flag:'wx'});fs.renameSync(temp,envPath)} finally {fs.rmSync(temp,{force:true})}
 Object.assign(env,values)
}
export function validateProviderConfig({apiKey,model}) {
  if(typeof apiKey!=='string' || !/^[A-Za-z0-9_.-]{16,256}$/.test(apiKey)) throw new Error('Enter a valid Gemini API key (letters, numbers, dots, underscores or hyphens).')
  if(typeof model!=='string' || !/^gemini-[a-zA-Z0-9][a-zA-Z0-9._-]{0,100}$/.test(model)) throw new Error('Enter a valid Gemini model name.')
  return {apiKey,model}
}
async function saveLegacy({data,current,envPath,env=process.env,fetchImpl=fetch}) {
  const rawKey = data.apiKeys
    ? (Array.isArray(data.apiKeys) ? data.apiKeys[0] : String(data.apiKeys).split(',')[0].trim())
    : (data.apiKey ?? env.GEMINI_API_KEY ?? current.apiKey)
  const config=validateProviderConfig({apiKey:rawKey,model:data.model ?? env.GEMINI_MODEL ?? current.model})
  if(data.test) {
    let response
    try {response=await fetchImpl(`https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(config.model)}`,{headers:{'x-goog-api-key':config.apiKey},signal:AbortSignal.timeout(10000)})} catch {throw new Error('Provider verification failed or timed out. Settings were not saved.')}
    if(!response.ok)throw new Error(`Provider verification failed (HTTP ${response.status}). Settings were not saved.`)
    await response.body?.cancel()
  }
  if(data.apiKeys) {
    const list = Array.isArray(data.apiKeys) ? data.apiKeys : String(data.apiKeys).split(',').map(k => k.trim()).filter(Boolean)
    for (const k of list) {
      if (typeof k !== 'string' || !/^[A-Za-z0-9_.-]{16,256}$/.test(k)) {
        throw new Error('All Gemini API keys in the pool must be valid.')
      }
    }
    writeEnvironment(envPath, { GEMINI_API_KEY: list[0], GEMINI_API_KEYS: list.join(','), GEMINI_MODEL: config.model }, env)
  } else if(data.apiKey!==undefined || data.model!==undefined) {
    writeEnvironment(envPath,{GEMINI_API_KEY:config.apiKey,GEMINI_MODEL:config.model},env)
  }
  return {success:true,providerConfigured:true,providerVerified:!!data.test}
}

export function parseGeminiKeys(env=process.env) {
 const raw = env.GEMINI_API_KEYS || env.GEMINI_API_KEY || ''
 if(!raw || typeof raw!=='string') return []
 if(raw.startsWith('[') && raw.endsWith(']')) {
  try {
   const parsed=JSON.parse(raw)
   if(Array.isArray(parsed)) return parsed.map(k=>typeof k==='string'?k.trim():k?.apiKey?.trim()).filter(k=>k && /^[A-Za-z0-9_.-]{16,256}$/.test(k))
  } catch {}
 }
 return raw.split(/[\n,]/).map(k=>k.trim()).filter(k=>k && /^[A-Za-z0-9_.-]{16,256}$/.test(k))
}

export function resolveDefaultTextProvider(env=process.env) {
 if(env.TEXT_PROVIDER) return env.TEXT_PROVIDER
 if(parseGeminiKeys(env).length>0) return 'gemini'
 if(env.LITELLM_BASE_URL) return 'litellm'
 if(env.COLIBRI_BASE_URL) return 'colibri'
 if(env.NINEROUTER_API_KEY) return '9router'
 return '9router'
}

function parseNineRouterKeys(env=process.env) {
 const keys=[]
 const raw=env.NINEROUTER_API_KEYS || ''
 for(const k of raw.split(/[\n,]/).map(s=>s.trim()).filter(Boolean)) if(!keys.includes(k)) keys.push(k)
 if(env.NINEROUTER_API_KEY && !keys.includes(env.NINEROUTER_API_KEY)) keys.unshift(env.NINEROUTER_API_KEY)
 return keys
}

export function getTextConfig(env=process.env) {
 const provider=resolveDefaultTextProvider(env)
 if(provider==='gemini') {
  const apiKeys=parseGeminiKeys(env)
  const apiKey=apiKeys[0] || env.GEMINI_API_KEY || ''
  return {provider,apiKey,apiKeys,model:env.GEMINI_MODEL || 'gemini-3.8-flash'}
 }
 if(provider==='9router') {
  const apiKeys=parseNineRouterKeys(env)
  return {provider,apiKey:apiKeys[0] || '',...(apiKeys.length>1?{apiKeys}:{}),model:env.NINEROUTER_MODEL || 'ag/gemini-4-hydrogen-low'}
 }
 if(provider==='litellm') {
  return {provider,baseUrl:normalizeOpenAiOrigin(env.LITELLM_BASE_URL || DEFAULT_LITELLM_ORIGIN),apiKey:env.LITELLM_API_KEY || '',model:env.LITELLM_MODEL || 'vertex_ai/gemini-2.5-flash'}
 }
 if(provider==='hymt3') {
  return {provider,baseUrl:normalizeOpenAiOrigin(env.HYMT3_BASE_URL || DEFAULT_HYMT3_ORIGIN),apiKey:'local-hymt3',model:env.HYMT3_MODEL || 'hy-mt3-7b'}
 }
 if(provider==='colibri') {
  return {provider,baseUrl:normalizeOpenAiOrigin(env.COLIBRI_BASE_URL || DEFAULT_COLIBRI_ORIGIN),apiKey:'local-colibri',model:env.COLIBRI_MODEL || 'qwen3.6'}
 }
 if(provider==='agy-acp') {
  return {provider,apiKey:'local-agy-acp',model:env.AGY_ACP_MODEL || 'gemini-3.8-flash'}
 }
 let keys=[];try {keys=JSON.parse(env.CODECRAFT_KEYS || '[]')} catch {}
 const key=Array.isArray(keys)?keys.find(k=>k && k.id===env.CODECRAFT_ACTIVE_KEY):null
 return {provider,apiKey:key?.apiKey || '',keyId:key?.id || '',model:env.CODECRAFT_MODEL || ''}
}
export function publicProviderConfig(env=process.env) {
 let keys=[];try {keys=JSON.parse(env.CODECRAFT_KEYS || '[]')} catch {}
 const text=getTextConfig(env)
 const geminiKeys=parseGeminiKeys(env)
 const providerConfigured=text.provider==='litellm' || text.provider==='colibri' ? (!!text.baseUrl && !!text.model) : text.provider==='hymt3' ? (isHyMt3ModelPresent() || !!env.HYMT3_BASE_URL) : text.provider==='agy-acp' ? isAgyAcpAvailable() : (!!text.apiKey && !!text.model)
 return {provider:text.provider,model:text.model,ninerouterModel:env.NINEROUTER_MODEL || 'ag/gemini-4-hydrogen-low',ninerouterConfigured:!!env.NINEROUTER_API_KEY,ninerouterEndpoint:NINEROUTER_ORIGIN,litellmBaseUrl:env.LITELLM_BASE_URL || DEFAULT_LITELLM_ORIGIN,litellmModel:env.LITELLM_MODEL || 'vertex_ai/gemini-2.5-flash',litellmConfigured:!!env.LITELLM_BASE_URL,hymt3BaseUrl:env.HYMT3_BASE_URL || DEFAULT_HYMT3_ORIGIN,hymt3Model:env.HYMT3_MODEL || 'hy-mt3-7b',hymt3Configured:isHyMt3ModelPresent() || !!env.HYMT3_BASE_URL,colibriBaseUrl:env.COLIBRI_BASE_URL || DEFAULT_COLIBRI_ORIGIN,colibriModel:env.COLIBRI_MODEL || 'qwen3.6',colibriConfigured:!!env.COLIBRI_BASE_URL,agyAcpModel:env.AGY_ACP_MODEL || 'gemini-3.8-flash',agyAcpConfigured:isAgyAcpAvailable(),activeKeyId:env.CODECRAFT_ACTIVE_KEY || '',codecraftModel:env.CODECRAFT_MODEL || '',geminiModel:env.GEMINI_MODEL || 'gemini-3.8-flash',keys:Array.isArray(keys)?keys.filter(k=>k && typeof k.id==='string' && typeof k.label==='string').map(k=>({id:k.id,label:k.label,masked:'••••••••'})):[],providerConfigured,geminiMediaConfigured:!!env.GEMINI_API_KEY,geminiKeyCount:geminiKeys.length}
}
export function saveProviderConfig(options) {return serialize(options.envPath,async()=>{
 const {data,env=process.env,envPath,fetchImpl=fetch}=options
 if(!data.provider && !data.action) {const result=await saveLegacy(options);return {...result,...publicProviderConfig(env)}}
 if(data.provider && !['gemini','codecraft','9router','litellm','hymt3','colibri','agy-acp'].includes(data.provider))throw new Error('Choose a valid text provider.')
 const values={}
 if(data.provider==='agy-acp') {
  if(data.action)throw new Error('Antigravity ACP settings do not support named-key actions.')
  const model=data.model ?? env.AGY_ACP_MODEL ?? 'gemini-3.8-flash'
  if(typeof model!=='string' || !/^[A-Za-z0-9][A-Za-z0-9._:/-]{0,150}$/.test(model))throw new Error('Enter a valid Antigravity ACP model ID.')
  if(data.test) {
   if(!isAgyAcpAvailable()) throw new Error('Antigravity CLI (agy) binary not found on this machine.')
   const result=await generateText({provider:'agy-acp',apiKey:'local-agy-acp',model,prompt:'Return exactly {"ok":true} as the requested result.',schema:{type:'object',properties:{ok:{type:'boolean'}},required:['ok'],additionalProperties:false},temperature:0,maxTokens:256,timeoutMs:45000,fetchImpl})
   if(result.data?.ok!==true)throw new Error('agy acp did not return the expected test result. Settings were not saved.')
  }
  writeEnvironment(envPath,{TEXT_PROVIDER:'agy-acp',AGY_ACP_MODEL:model},env)
  return {success:true,...publicProviderConfig(env),providerVerified:!!data.test}
 }
 if(data.provider==='colibri') {
  if(data.action)throw new Error('Colibri local settings do not support named-key actions.')
  const rawBaseUrl=data.baseUrl ?? env.COLIBRI_BASE_URL ?? DEFAULT_COLIBRI_ORIGIN
  let parsedUrl
  try { parsedUrl = new URL(String(rawBaseUrl || '').trim()) } catch { throw new Error('Enter a valid local Colibri HTTP base URL.') }
  if(!['http:','https:'].includes(parsedUrl.protocol)) throw new Error('Enter a valid local Colibri HTTP base URL.')
  const baseUrl=normalizeOpenAiOrigin(parsedUrl.toString())
  const model=data.model ?? env.COLIBRI_MODEL ?? 'qwen3.6'
  if(typeof model!=='string' || !/^[A-Za-z0-9][A-Za-z0-9._:/-]{0,150}$/.test(model))throw new Error('Enter a valid Colibri model ID.')
  if(data.test) {
   const result=await generateText({provider:'colibri',baseUrl,apiKey:'local-colibri',model,prompt:'Return exactly {"ok":true} as the requested result.',schema:{type:'object',properties:{ok:{type:'boolean'}},required:['ok'],additionalProperties:false},temperature:0,maxTokens:256,timeoutMs:45000,fetchImpl})
   if(result.data?.ok!==true)throw new Error('Colibri did not return the expected test result. Settings were not saved.')
  }
  writeEnvironment(envPath,{TEXT_PROVIDER:'colibri',COLIBRI_BASE_URL:baseUrl,COLIBRI_MODEL:model},env)
  return {success:true,...publicProviderConfig(env),providerVerified:!!data.test}
 }
 if(data.provider==='hymt3') {
  if(data.action)throw new Error('Offline Hy-MT3 settings do not support named-key actions.')
  const rawBaseUrl=data.baseUrl ?? env.HYMT3_BASE_URL ?? DEFAULT_HYMT3_ORIGIN
  let parsedUrl
  try { parsedUrl = new URL(String(rawBaseUrl || '').trim()) } catch { throw new Error('Enter a valid local Hy-MT3 HTTP base URL.') }
  if(!['http:','https:'].includes(parsedUrl.protocol)) throw new Error('Enter a valid local Hy-MT3 HTTP base URL.')
  const baseUrl=normalizeOpenAiOrigin(parsedUrl.toString())
  const model=data.model ?? env.HYMT3_MODEL ?? 'hy-mt3-7b'
  if(typeof model!=='string' || !/^[A-Za-z0-9][A-Za-z0-9._:/-]{0,150}$/.test(model))throw new Error('Enter a valid Hy-MT3 model ID.')
  if(data.test) {
   const { ensureHyMt3Server } = await import('./hyMt3Service.js')
   if(fetchImpl===fetch && process.env.NODE_ENV!=='test' && !process.env.NODE_TEST_CONTEXT) {
    await ensureHyMt3Server({ baseUrl, fetchImpl })
   }
   const probe=await fetchImpl(`${baseUrl}/models`,{signal:AbortSignal.timeout(5000)})
   if(!probe.ok)throw new Error(`Offline Hy-MT3 server check failed (HTTP ${probe.status}). Settings were not saved.`)
  }
  writeEnvironment(envPath,{TEXT_PROVIDER:'hymt3',HYMT3_BASE_URL:baseUrl,HYMT3_MODEL:model},env)
  return {success:true,...publicProviderConfig(env),providerVerified:!!data.test}
 }
 if(data.provider==='litellm') {
  if(data.action)throw new Error('LiteLLM settings do not support named-key actions.')
  const rawBaseUrl=data.baseUrl ?? env.LITELLM_BASE_URL ?? DEFAULT_LITELLM_ORIGIN
  let parsedUrl
  try { parsedUrl = new URL(String(rawBaseUrl || '').trim()) } catch { throw new Error('Enter a valid LiteLLM HTTP/HTTPS base URL.') }
  if(!['http:','https:'].includes(parsedUrl.protocol)) throw new Error('Enter a valid LiteLLM HTTP/HTTPS base URL.')
  const baseUrl=normalizeOpenAiOrigin(parsedUrl.toString())
  const apiKey=data.apiKey === undefined ? (env.LITELLM_API_KEY || '') : String(data.apiKey).trim()
  const model=data.model ?? env.LITELLM_MODEL ?? 'vertex_ai/gemini-2.5-flash'
  if(typeof model!=='string' || !/^[A-Za-z0-9][A-Za-z0-9._:/-]{0,150}$/.test(model))throw new Error('Enter a valid LiteLLM model ID.')
  if(data.test) {
   const result=await generateText({provider:'litellm',baseUrl,apiKey,model,prompt:'Return exactly {"ok":true} as the requested result.',schema:{type:'object',properties:{ok:{type:'boolean'}},required:['ok'],additionalProperties:false},temperature:0,maxTokens:256,timeoutMs:45000,fetchImpl})
   if(result.data?.ok!==true)throw new Error('LiteLLM did not return the expected test result. Settings were not saved.')
  }
  writeEnvironment(envPath,{TEXT_PROVIDER:'litellm',LITELLM_BASE_URL:baseUrl,LITELLM_API_KEY:apiKey,LITELLM_MODEL:model},env)
  return {success:true,...publicProviderConfig(env),providerVerified:!!data.test}
 }
 if(data.provider==='9router') {
  if(data.action)throw new Error('9router settings do not support named-key actions.')
  const apiKey=data.apiKey === '' || data.apiKey === undefined ? env.NINEROUTER_API_KEY || '' : data.apiKey
  const model=data.model ?? env.NINEROUTER_MODEL ?? 'ag/gemini-4-hydrogen-low'
  if(typeof apiKey!=='string' || !/^[A-Za-z0-9_.-]{16,256}$/.test(apiKey))throw new Error('Enter a valid 9router API key.')
  if(typeof model!=='string' || !/^[A-Za-z0-9][A-Za-z0-9._:/-]{0,150}$/.test(model))throw new Error('Enter a valid 9router model ID.')
  // Verify a candidate with real inference before replacing the saved selection.
  if(data.test) {
   const result=await generateText({provider:'9router',apiKey,model,prompt:'Return exactly {"ok":true} as the requested result.',schema:{type:'object',properties:{ok:{type:'boolean'}},required:['ok'],additionalProperties:false},temperature:0,maxTokens:512,timeoutMs:45000,fetchImpl})
   if(result.data?.ok!==true)throw new Error('9router did not return the expected test result. Settings were not saved.')
  }
  writeEnvironment(envPath,{TEXT_PROVIDER:'9router',NINEROUTER_API_KEY:apiKey,NINEROUTER_MODEL:model},env)
  return {success:true,...publicProviderConfig(env),providerVerified:!!data.test}
 }
 let keys=[];try {keys=JSON.parse(env.CODECRAFT_KEYS || '[]')} catch {}
 if(!Array.isArray(keys))throw new Error('Invalid saved key configuration.')
 const action=data.action
 if(action==='add') {
  if(typeof data.label!=='string' || !/^[A-Za-z0-9][A-Za-z0-9 _.-]{0,47}$/.test(data.label))throw new Error('Enter a key name using 1–48 letters, numbers, spaces, dots or hyphens.')
  if(typeof data.apiKey!=='string' || !/^[A-Za-z0-9_.-]{16,256}$/.test(data.apiKey))throw new Error('Enter a valid CodeCraft API key.')
  if(keys.length>=20)throw new Error('A maximum of 20 named keys is supported.')
  const key={id:randomUUID(),label:data.label,apiKey:data.apiKey};keys=[...keys,key];values.CODECRAFT_ACTIVE_KEY=key.id
 } else if(action==='select' || action==='remove') {
  if(!keys.some(k=>k.id===data.keyId))throw new Error('Choose a saved key.')
  if(action==='select')values.CODECRAFT_ACTIVE_KEY=data.keyId
  else {keys=keys.filter(k=>k.id!==data.keyId);if(env.CODECRAFT_ACTIVE_KEY===data.keyId)values.CODECRAFT_ACTIVE_KEY=''}
 } else if(action && action!=='models')throw new Error('Unknown settings action.')
 if(action && action!=='models')values.CODECRAFT_KEYS=JSON.stringify(keys)
 if(data.provider && action!=='models')values.TEXT_PROVIDER=data.provider
 if(data.model!==undefined && action!=='models') {
  const provider=data.provider || resolveDefaultTextProvider(env)
  if(provider==='gemini') {validateProviderConfig({apiKey:env.GEMINI_API_KEY || data.apiKey,model:data.model});values.GEMINI_MODEL=data.model}
  else {if(typeof data.model!=='string' || !/^[A-Za-z0-9][A-Za-z0-9._:/-]{0,150}$/.test(data.model))throw new Error('Enter a valid CodeCraft model ID.');values.CODECRAFT_MODEL=data.model}
 }
 const candidate={...env,...values},selected=getTextConfig(action==='models'?{...candidate,TEXT_PROVIDER:'codecraft'}:candidate)
 // A model selection is always checked against the authenticated catalog before saving.
 let models
 if(action==='models' || (selected.provider==='codecraft' && (data.test || data.model!==undefined))) {
  if(!selected.apiKey)throw new Error('Add and select a CodeCraft key first.')
  models=await discoverCodeCraftModels(selected.apiKey,{fetchImpl})
  if(action!=='models' && !models.some(m=>m.id===selected.model && m.jsonMode))throw new Error('Select an available model with JSON mode support. Settings were not saved.')
 }
 if(selected.provider==='gemini' && data.test) await saveLegacy({data:{test:true},current:selected,envPath,env:candidate,fetchImpl})
 if(Object.keys(values).length)writeEnvironment(envPath,values,env)
 return {success:true,...publicProviderConfig(env),providerVerified:!!data.test,...(models?{models}: {})}
})}

// Load only provider-owned names. No evaluation or broad environment logging.
export function loadProviderEnvironment(envPath,env=process.env) {
 if(!fs.existsSync(envPath))return
 const content=fs.readFileSync(envPath,'utf8')
 for(const name of ['TEXT_PROVIDER','GEMINI_API_KEY','GEMINI_API_KEYS','GEMINI_MODEL','CODECRAFT_MODEL','CODECRAFT_ACTIVE_KEY','CODECRAFT_KEYS','NINEROUTER_API_KEY','NINEROUTER_MODEL','LITELLM_BASE_URL','LITELLM_API_KEY','LITELLM_MODEL','COLIBRI_BASE_URL','COLIBRI_MODEL','AGY_ACP_MODEL','CLIPROXY_BASE_URL','CLIPROXY_API_KEY','CLIPROXY_MODEL','SAMLENG_NINEROUTER_CONCURRENCY']) {
  if(env[name]!==undefined)continue
  const match=content.match(new RegExp(`^(?:export\\s+)?${name}\\s*=([^\\r\\n]*)$`,'m'))
  if(match) {let value=match[1].trim();if(value.length>=2 && ((value[0]==="'" && value.at(-1)==="'") || (value[0]==='"' && value.at(-1)==='"')))value=value.slice(1,-1);env[name]=value}
 }
}
