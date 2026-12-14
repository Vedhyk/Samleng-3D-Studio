import { randomUUID } from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'

export class JobManager {
  constructor(runtimeDir) {
    this.runtimeDir = runtimeDir
    this.jobsPath = path.join(runtimeDir, 'jobs.json')
    this.resultsDir=path.join(runtimeDir,'job-results')
    fs.mkdirSync(runtimeDir, { recursive: true })
    fs.mkdirSync(this.resultsDir,{recursive:true})
    this.controllers = new Map()
    this.settlements = new Map()
    this.jobs = this.#load()
    for (const job of Object.values(this.jobs)) {
      // A persisted false belongs to an earlier process; local settlement is unknown.
      if (job.workerSettled === false) job.workerSettled = null
      if(job.result && /^[a-zA-Z0-9_-]+$/.test(job.id)) {
        const resultPath=path.join(this.resultsDir,`${job.id}.json`)
        const tempResultPath = `${resultPath}.${process.pid}.${Date.now()}.${Math.random().toString(36).slice(2)}.tmp`
        fs.writeFileSync(tempResultPath, JSON.stringify(job.result), { mode: 0o600 })
        fs.renameSync(tempResultPath, resultPath)
        job.resultFile=`${job.id}.json`;job.result=null
      }
      if (job.status === 'queued' || job.status === 'running') {
        Object.assign(job, {
          status: 'interrupted',
          workerSettled: null,
          message: 'The previous app session ended before this job completed.',
          updatedAt: new Date().toISOString()
        })
      }
      if(job.resultFile && (!/^[a-zA-Z0-9_-]+$/.test(job.id) || !fs.existsSync(path.join(this.resultsDir,`${job.id}.json`)))) {
        Object.assign(job,{status:'interrupted',message:'Saved result is unavailable. Resume compatible completed stages.',result:null})
      }
    }
    this.prune()
    this.#persist()
  }

  create(type, runner, {request=null}={}) {
    const id = randomUUID()
    const now = new Date().toISOString()
    const job = {
      id,
      type,
      status: 'queued',
      workerSettled: false,
      progress: 0,
      message: 'Queued',
      createdAt: now,
      updatedAt: now,
      result: null,
      error: null,
      request
    }
    const controller = new AbortController()
    this.controllers.set(id, controller)
    this.jobs[id] = job
    this.#persist()

    let markSettled
    this.settlements.set(id,new Promise(resolve=>{markSettled=resolve}))
    queueMicrotask(async () => {
      if (controller.signal.aborted) { this.controllers.delete(id); this.#update(id,{workerSettled:true});this.settlements.delete(id);markSettled(); return }
      this.#update(id, { status: 'running', message: 'Processing' })
      try {
        const result = await runner(progress => {
          if (controller.signal.aborted) {
            if (progress.metrics || progress.providerStage) this.#update(id, {
              ...(progress.metrics?{metrics:progress.metrics}:{}),
              ...(progress.providerStage?{providerStages:[...(this.jobs[id].providerStages || []).slice(-999),progress.providerStage]}:{})
            })
            return
          }
          const {checkpoint,resourceTiming,retry,providerStage,...fields}=progress
          const clearRetry = retry === null || (!retry && (providerStage?.status === 'complete' || providerStage?.status === 'completed'))
          this.#update(id, {
            ...(checkpoint?{checkpoints:{...this.jobs[id].checkpoints,[`${checkpoint.stage}:${checkpoint.key}`]:checkpoint}}:{}),
            ...(resourceTiming?{resourceTimings:[...(this.jobs[id].resourceTimings || []).slice(-199),resourceTiming]}:{}),
            ...(retry?{retry}:clearRetry?{retry:null}:{}),
            ...(providerStage?{providerStages:[...(this.jobs[id].providerStages || []).slice(-999),providerStage]}:{}),
            ...fields,
            progress: progress.progress == null ? this.jobs[id].progress : Math.max(0, Math.min(100, Number(progress.progress) || 0)),
            message: progress.message || this.jobs[id].message
          })
        }, controller.signal)
        controller.signal.throwIfAborted()
        const resultPath=path.join(this.resultsDir,`${id}.json`),temporary=`${resultPath}.tmp`
        fs.writeFileSync(temporary,JSON.stringify(result),{mode:0o600});fs.renameSync(temporary,resultPath)
        this.#update(id, { status: 'completed', progress: 100, message: result?.reviewRequired?'Draft needs timing review':'Completed', result:null,resultFile:`${id}.json` })
      } catch (error) {
        this.#update(id, {
          status: controller.signal.aborted ? 'cancelled' : 'failed',
          message: controller.signal.aborted ? 'Cancelled' : 'Failed',
          error: error instanceof Error ? error.message : String(error)
        })
      } finally { this.controllers.delete(id); this.#update(id,{workerSettled:true});this.settlements.delete(id);markSettled() }
    })

    return job
  }

  async shutdown() {
    const waiting=[...this.settlements.values()]
    for(const id of this.controllers.keys()) this.cancel(id)
    await Promise.allSettled(waiting)
  }

  cancel(id) {
    const job = this.get(id)
    if (!job) return null
    if (['queued', 'running'].includes(job.status)) {
      try {
        this.controllers.get(id)?.abort()
      } catch (err) {
        if (err.name !== 'AbortError' && err.code !== 'ABORT_ERR') throw err
      }
      this.#update(id, { status: 'cancelled', message: 'Cancelled', result: null })
    }
    return this.get(id)
  }

  get(id) {
    const job=this.jobs[id]
    if(!job) return null
    if(!job.resultFile) return job
    if(!/^[a-zA-Z0-9_-]+$/.test(job.id)) return null
    try {return {...job,result:JSON.parse(fs.readFileSync(path.join(this.resultsDir,`${job.id}.json`),'utf8'))}} catch {return {...job,status:'interrupted',error:'Saved result is unavailable. Resume compatible completed stages.',result:null}}
  }

  list(limit = 50) {
    return Object.values(this.jobs)
      .sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime())
      .slice(0, limit)
      .map(job=>({...job,result:null}))
  }

  prune(maxAgeMs = 7 * 24 * 60 * 60 * 1000) {
    const cutoff = Date.now() - maxAgeMs
    let removed = 0
    for (const [id, job] of Object.entries(this.jobs)) {
      if (!['queued','running'].includes(job.status) && new Date(job.updatedAt || job.createdAt).getTime() < cutoff) {
        if(/^[a-zA-Z0-9_-]+$/.test(id)) fs.rmSync(path.join(this.resultsDir,`${id}.json`),{force:true})
        delete this.jobs[id]
        removed++
      }
    }
    if (removed > 0) this.#persist()
    return removed
  }

  #update(id, patch) {
    if (!this.jobs[id]) return
    this.jobs[id] = { ...this.jobs[id], ...patch, updatedAt: new Date().toISOString() }
    this.#persist()
  }

  #load() {
    try {
      return JSON.parse(fs.readFileSync(this.jobsPath, 'utf8'))
    } catch {
      return {}
    }
  }

  #persist() {
    const temporaryPath = `${this.jobsPath}.${process.pid}.${Date.now()}.${Math.random().toString(36).slice(2)}.tmp`
    try {
      fs.writeFileSync(temporaryPath, JSON.stringify(this.jobs, null, 2), { mode: 0o600 })
      fs.renameSync(temporaryPath, this.jobsPath)
    } catch {
      try { if (fs.existsSync(temporaryPath)) fs.unlinkSync(temporaryPath) } catch {}
    }
  }
}
