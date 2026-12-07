import React, { useCallback, useEffect, useState } from 'react'

const PAGES = ["址笺眉", "网段匣", "发现笺", "租牒本", "续命轨", "争址阱", "主机谱", "址核位", "续释窗", "热切证"]
const LIST_MAP = {
  网段匣: '网段匣',
  发现笺: '发现笺',
  租牒本: '租牒本',
  续命轨: '续命轨',
  争址阱: '争址阱',
  主机谱: '主机谱',
  续释窗: '续释窗',
  热切证: '热切证',
  址核位: null,
  址笺眉: null,
}
const 门页 = new Set(['续释窗', '热切证'])

function 读错(err) {
  let raw = err?.message || String(err || '')
  if (raw.startsWith('Error: ')) raw = raw.slice(7)
  try {
    const j = JSON.parse(raw)
    const d = j.detail
    if (typeof d === 'string') {
      if (d === 'Not Found') return '接口不存在或路径写错了'
      return d
    }
    if (Array.isArray(d) && d[0]?.msg) return d.map((x) => x.msg).join('；')
    if (j.错码) return String(j.错码)
  } catch (_) { /* 非 JSON */ }
  if (/not found/i.test(raw)) return '接口不存在或路径写错了'
  return raw || '请求失败'
}

async function api(path, opts) {
  const r = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  })
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

function 回执文案(path, r) {
  if (!r || typeof r !== 'object') return String(r)
  if (r.ok === false) return `未成：${r.错码 || '未知原因'}`
  if (path.includes('址面卸净')) return '址面已卸净。租牒与主机谱归空。'
  if (path.includes('开匣划段')) return `网段 ${r.段号 || ''} 已开。`
  if (path.includes('塞入发现笺')) return `发现笺 ${r.笺号 || ''} 待应答。`
  if (path.includes('签发租牒')) return `已发租 ${r.牒号 || ''} → ${r.地址 || '—'}`
  if (path.includes('延牒加代')) return `续成世代 ${r.租约世代 ?? '—'}。`
  if (path.includes('收牒还址')) return `已释放 ${r.牒号 || ''}。`
  if (path.includes('记入争址阱')) return `争址阱 ${r.阱号 || ''} 已开。`
  if (path.includes('合阱收址')) return `争址已收 ${r.阱号 || ''}。`
  if (path.includes('发址砍半票')) return '已打砍半脏票，址核位会未齐。'
  if (path.includes('续窗开')) return `${r.窗类 || '续窗'} 已开：${r.窗号 || ''}（牒 ${r.牒号 || ''}）。`
  if (path.includes('续窗闭')) return `续窗闭成，证 ${r.证号 || '—'}，世代 ${r.租约世代 ?? '—'}。`
  if (path.includes('释窗开')) return `释窗已开：${r.窗号 || ''}（牒 ${r.牒号 || ''}）。`
  if (path.includes('释窗闭')) return `释窗闭成，证 ${r.证号 || '—'}，牒 ${r.牒号 || ''} 已还址。`
  if (path.includes('半写票')) return `半写留残：${r.窗号 || ''}；无轨无证，闭窗必红。`
  if (path.includes('残窗拉起')) return `残窗已回空 ${r.清数 ?? ''} 扇，不补票；须分窗重走。`
  if (path.includes('续释切号')) return `分窗串联成：续证 ${r.续证号 || ''} / 释证 ${r.释证号 || ''}（牒 ${r.牒号 || ''}）。`
  if (path.includes('用证')) return r.ok ? `票证核对通过：${r.行?.证号 || ''} 属牒 ${r.行?.牒号 || ''}。` : `未成：${r.错码}`
  if (path.includes('读热切证')) return `本牒热切证 ${r.行?.length ?? 0} 张。`
  if (path.includes('导出热切流水')) return `导出热切流水 ${r.总数 ?? 0} 条。`
  if (path.includes('热切流水')) return `流水第 ${r.页}/${r.页数} 页，共 ${r.总 ?? 0} 条。`
  if (path.includes('门夹具就位')) return `夹具 ${r.名 || ''} 就位：${(r.牒号 || []).join('、')}${r.残窗号 ? '；残窗 ' + r.残窗号 : ''}。`
  return '操作完成。'
}

export default function App() {
  const [page, setPage] = useState('址笺眉')
  const [概, set概] = useState(null)
  const [rows, setRows] = useState([])
  const [核, set核] = useState(null)
  const [门核, set门核] = useState(null)
  const [牒号, set牒号] = useState('')
  const [证号, set证号] = useState('')
  const [msg, setMsg] = useState('')
  const [bad, setBad] = useState(false)

  const refresh = useCallback(async () => {
    const g = await api('/api/址况览')
    set概(g)
    set门核(await api('/api/续释门核位'))
    if (page === '址核位') {
      set核(await api('/api/址核位'))
      setRows([])
    } else if (LIST_MAP[page]) {
      setRows(await api('/api/列表/' + LIST_MAP[page]))
      set核(null)
    } else {
      setRows([])
      set核(null)
    }
  }, [page])

  useEffect(() => {
    refresh()
      .then(() => { setBad(false) })
      .catch((e) => { setBad(true); setMsg(读错(e)) })
  }, [refresh])

  async function act(path, body) {
    setMsg('')
    setBad(false)
    try {
      const r = await api(path, { method: 'POST', body: body ? JSON.stringify(body) : undefined })
      setMsg(回执文案(path, r))
      await refresh()
    } catch (e) {
      setBad(true)
      setMsg(读错(e))
    }
  }

  const cols = rows[0] ? Object.keys(rows[0]) : []

  async function 门作(path, body) {
    if (!body.牒号) {
      setBad(true); setMsg('先填目标牒号。'); return
    }
    await act(path, body)
  }

  async function 读证() {
    setMsg(''); setBad(false)
    try {
      const body = 证号 ? { 证号: 证号, 牒号: 牒号 || undefined } : { 牒号: 牒号 }
      const r = await api('/api/读热切证', { method: 'POST', body: JSON.stringify(body) })
      setMsg(回执文案('/api/读热切证', r))
      setRows(r.行 || [])
    } catch (e) {
      setBad(true); setMsg(读错(e))
    }
  }

  return (
    <div className="app">
      <header className="hero">
        <h1 className="brand">址钉</h1>
        <p className="tagline">划池、签发租牒、续释与争址收回；租牒与在线主机同票可核。</p>
      </header>

      <nav className="chips" aria-label="主链导航">
        {PAGES.map((p) => (
          <button key={p} className={`chip${page === p ? ' active' : ''}`} onClick={() => setPage(p)}>
            {p}
          </button>
        ))}
      </nav>

      <main className="main">
        <section className="panel">
          <h2>水位</h2>
          <div className="stats">
            <div className="stat"><b>{概?.段开 ?? '—'}</b><span>段开</span></div>
            <div className="stat"><b>{概?.笺答 ?? '—'}</b><span>笺答</span></div>
            <div className="stat"><b>{概?.牒活 ?? '—'}</b><span>牒活</span></div>
            <div className="stat"><b>{概?.续成 ?? '—'}</b><span>续成</span></div>
            <div className="stat"><b>{概?.阱收 ?? '—'}</b><span>阱收</span></div>
            <div className="stat"><b>{概?.机在 ?? '—'}</b><span>机在</span></div>
          </div>
        </section>

        <section className="panel">
          <h2>{page}</h2>
          <div className="actions">
            <button className="act" onClick={() => act('/api/址面卸净')}>址面卸净</button>
            <button className="act" onClick={() => act('/api/开匣划段', { 段号: '段甲' })}>开匣划段</button>
            <button className="act" onClick={() => act('/api/塞入发现笺', { 主机指纹: '机甲' })}>塞入发现笺</button>
            <button className="act" onClick={() => act('/api/签发租牒')}>签发租牒</button>
            <button className="act" onClick={() => act('/api/延牒加代')}>延牒加代</button>
            <button className="act" onClick={() => act('/api/收牒还址')}>收牒还址</button>
            <button className="act" onClick={() => act('/api/记入争址阱')}>记入争址阱</button>
            <button className="act" onClick={() => act('/api/合阱收址')}>合阱收址</button>
            <button className="act warn" onClick={() => act('/api/发址砍半票')}>发址砍半票</button>
          </div>
          {msg ? <div className={`msg${bad ? ' bad' : ' ok'}`}>{msg}</div> : null}

          {page === '址核位' && 核 ? (
            <div className="核格">
              <div className="cell">核对位 <strong>{核.核对位}</strong></div>
              <div className="cell">段开 <strong>{核.段开}</strong></div>
              <div className="cell">牒活 <strong>{核.牒活}</strong></div>
              <div className="cell">机在 <strong>{核.机在}</strong></div>
              <div className="cell">砍半脏 <strong>{核.砍半脏 ? '是' : '否'}</strong></div>
            </div>
          ) : null}

          {门页.has(page) ? (
            <div className="门区">
              <div className="门输入">
                <label>目标牒号
                  <input value={牒号} onChange={(e) => set牒号(e.target.value)} placeholder="如 牒-0002" />
                </label>
                {page === '热切证' ? (
                  <label>证号
                    <input value={证号} onChange={(e) => set证号(e.target.value)} placeholder="留空读全牒证" />
                  </label>
                ) : null}
              </div>
              <div className="门徽">
                段徽
                <strong className={门核?.段徽 === '红' ? '徽红' : '徽绿'}>
                  {门核?.段徽 || '—'}
                </strong>
                {门核?.红由?.length ? (
                  <ul className="红由">{门核.红由.map((x, i) => <li key={i}>{x}</li>)}</ul>
                ) : <span className="empty">无红由：禁续释同窗画绿。</span>}
              </div>
              {page === '续释窗' ? (
                <div className="actions">
                  <button className="act" onClick={() => 门作('/api/续窗开', { 牒号 })}>续窗开</button>
                  <button className="act" onClick={() => 门作('/api/续窗闭', { 牒号 })}>续窗闭</button>
                  <button className="act" onClick={() => 门作('/api/释窗开', { 牒号 })}>释窗开</button>
                  <button className="act" onClick={() => 门作('/api/释窗闭', { 牒号 })}>释窗闭</button>
                  <button className="act" onClick={() => 门作('/api/续释切号', { 牒号 })}>续释切号（分窗串联）</button>
                  <button className="act warn" onClick={() => 门作('/api/半写票', { 牒号, 窗类: '续窗' })}>半写票（留残）</button>
                  <button className="act warn" onClick={() => 门作('/api/残窗拉起', { 牒号 })}>残窗拉起（回空）</button>
                  <button className="act" onClick={() => 门作('/api/门夹具就位', { 名: 'renew_rel_ok' })}>夹具 renew_rel_ok</button>
                  <button className="act" onClick={() => 门作('/api/门夹具就位', { 名: 'renew_rel_torn' })}>夹具 renew_rel_torn</button>
                </div>
              ) : (
                <div className="actions">
                  <button className="act" onClick={读证}>读热切证</button>
                  <button className="act" onClick={() => 门作('/api/用证', { 牒号, 证号 })}>用证（邻牒禁串）</button>
                  <button className="act" onClick={() => act('/api/热切流水', { 页: 1, 页幅: 15 })}>热切流水（首页）</button>
                  <button className="act" onClick={() => act('/api/热切流水', { 页: 2, 页幅: 15 })}>热切流水（回翻第二页）</button>
                  <button className="act" onClick={() => act('/api/导出热切流水', { 牒号: 牒号 || undefined })}>导出热切流水</button>
                </div>
              )}
              {门核?.行?.length ? (
                <table className="门表">
                  <thead>
                    <tr>
                      {['牒号', '地址', '牒态', '热切证有无', '续态', '释态', '开窗', '残窗'].map((c) => <th key={c}>{c}</th>)}
                    </tr>
                  </thead>
                  <tbody>
                    {门核.行.map((r) => (
                      <tr key={r.牒号} onClick={() => set牒号(r.牒号)} className="点牒">
                        <td>{r.牒号}</td><td>{r.地址}</td><td>{r.牒态}</td>
                        <td>{r.热切证有无}({r.热切证数})</td>
                        <td>{r.续态}</td><td>{r.释态}</td>
                        <td>{r.开窗}</td><td>{r.残窗}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : null}
            </div>
          ) : null}

          {page === '址笺眉' ? (
            <p className="empty">从开匣划段开始，再塞入发现笺、签发租牒；址核位看同票是否齐。</p>
          ) : null}

          {LIST_MAP[page] ? (
            rows.length ? (
              <table>
                <thead>
                  <tr>{cols.map((c) => <th key={c}>{c}</th>)}</tr>
                </thead>
                <tbody>
                  {rows.map((r, i) => (
                    <tr key={i}>{cols.map((c) => <td key={c}>{String(r[c])}</td>)}</tr>
                  ))}
                </tbody>
              </table>
            ) : <p className="empty">尚无行。</p>
          ) : null}
        </section>
      </main>
    </div>
  )
}
