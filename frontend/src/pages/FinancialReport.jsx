import { useEffect, useState } from 'react'
import api, { parseError } from '../api/client'
import { Card, Input, PageHeader, Spinner, cx, useToast } from '../components/ui'

const money = (n) => `৳ ${Number(n || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`

function Table({ title, rows, total, totalLabel = 'Total' }) {
  return (
    <Card className="overflow-hidden">
      {title && <h3 className="border-b border-slate-200 bg-slate-50 px-4 py-2.5 text-sm font-semibold text-slate-700">{title}</h3>}
      <table className="min-w-full text-sm">
        <tbody className="divide-y divide-slate-100">
          {rows.map((r) => (
            <tr key={r.code}>
              <td className="w-20 px-4 py-2 text-slate-400">{r.code}</td>
              <td className="px-4 py-2 text-slate-700">{r.name}</td>
              <td className="px-4 py-2 text-right tabular-nums">{money(r.balance)}</td>
            </tr>
          ))}
          {!rows.length && <tr><td className="px-4 py-4 text-center text-slate-400" colSpan={3}>Nothing posted</td></tr>}
        </tbody>
        <tfoot>
          <tr className="border-t-2 border-slate-200 font-semibold">
            <td />
            <td className="px-4 py-2.5">{totalLabel}</td>
            <td className="px-4 py-2.5 text-right tabular-nums">{money(total)}</td>
          </tr>
        </tfoot>
      </table>
    </Card>
  )
}

export default function FinancialReport({ config }) {
  const toast = useToast()
  const year = new Date().getFullYear()
  const [range, setRange] = useState({ start: `${year}-01-01`, end: `${year}-12-31` })
  const [data, setData] = useState(null)

  useEffect(() => {
    let alive = true
    setData(null)
    api.get(`/accounting/reports/${config.kind}/`, { params: range })
      .then((r) => alive && setData(r.data))
      .catch((e) => toast(parseError(e).message, 'error'))
    return () => { alive = false }
  }, [config.kind, range, toast])

  return (
    <>
      <PageHeader title={config.title} breadcrumb={config.breadcrumb} subtitle="Built from posted vouchers and opening balances." />
      <Card className="mb-4 flex flex-wrap items-center gap-3 p-4 text-sm text-slate-600">
        <label className="flex items-center gap-2">From <Input type="date" className="w-40" value={range.start} onChange={(e) => setRange({ ...range, start: e.target.value })} /></label>
        <label className="flex items-center gap-2">To <Input type="date" className="w-40" value={range.end} onChange={(e) => setRange({ ...range, end: e.target.value })} /></label>
      </Card>

      {!data ? (
        <div className="flex justify-center py-20"><Spinner /></div>
      ) : config.kind === 'trial-balance' ? (
        <Card className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
                <th className="px-4 py-3">Code</th><th className="px-4 py-3">Account</th><th className="px-4 py-3">Type</th>
                <th className="px-4 py-3 text-right">Debit</th><th className="px-4 py-3 text-right">Credit</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.rows.map((r) => (
                <tr key={r.code}>
                  <td className="px-4 py-2 text-slate-400">{r.code}</td>
                  <td className="px-4 py-2">{r.name}</td>
                  <td className="px-4 py-2 capitalize text-slate-500">{r.type}</td>
                  <td className="px-4 py-2 text-right tabular-nums">{Number(r.tb_debit) ? money(r.tb_debit) : ''}</td>
                  <td className="px-4 py-2 text-right tabular-nums">{Number(r.tb_credit) ? money(r.tb_credit) : ''}</td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr className="border-t-2 border-slate-200 font-semibold">
                <td colSpan={3} className="px-4 py-3">
                  Total {Number(data.totals.debit).toFixed(2) === Number(data.totals.credit).toFixed(2)
                    ? <span className="ml-2 text-xs font-medium text-emerald-600">balanced</span>
                    : <span className="ml-2 text-xs font-medium text-rose-600">not balanced</span>}
                </td>
                <td className="px-4 py-3 text-right tabular-nums">{money(data.totals.debit)}</td>
                <td className="px-4 py-3 text-right tabular-nums">{money(data.totals.credit)}</td>
              </tr>
            </tfoot>
          </table>
        </Card>
      ) : config.kind === 'income-statement' ? (
        <div className="space-y-4">
          <div className="grid gap-4 lg:grid-cols-2">
            <Table title="Income" rows={data.income} total={data.totals.income} totalLabel="Total income" />
            <Table title="Expenses" rows={data.expense} total={data.totals.expense} totalLabel="Total expenses" />
          </div>
          <Card className={cx('flex items-center justify-between p-5 text-lg font-semibold', Number(data.totals.net) >= 0 ? 'text-emerald-700' : 'text-rose-700')}>
            <span>{Number(data.totals.net) >= 0 ? 'Net surplus' : 'Net deficit'}</span>
            <span className="tabular-nums">{money(data.totals.net)}</span>
          </Card>
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          <Table title="Assets" rows={data.assets} total={data.totals.assets} totalLabel="Total assets" />
          <div className="space-y-4">
            <Table title="Liabilities" rows={data.liabilities} total={data.liabilities.reduce((s, r) => s + Number(r.balance), 0)} />
            <Table
              title="Equity"
              rows={[...data.equity, { code: '—', name: 'Surplus for the period', balance: data.profit }]}
              total={data.totals.liabilities_equity - data.liabilities.reduce((s, r) => s + Number(r.balance), 0)}
            />
            <Card className="flex justify-between p-4 font-semibold"><span>Liabilities + equity</span><span className="tabular-nums">{money(data.totals.liabilities_equity)}</span></Card>
          </div>
        </div>
      )}
    </>
  )
}
