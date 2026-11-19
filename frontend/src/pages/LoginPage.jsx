import { useState } from 'react'
import { Navigate } from 'react-router-dom'
import { Eye, EyeOff, GraduationCap, LogIn } from 'lucide-react'
import { useAuth } from '../auth/AuthContext'
import { parseError } from '../api/client'
import { Button, Field, Input } from '../components/ui'

const APP_NAME = import.meta.env.VITE_APP_NAME || 'School ERP'

export default function LoginPage() {
  const { user, login } = useAuth()
  const [form, setForm] = useState({ username: '', password: '' })
  const [show, setShow] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  if (user) return <Navigate to="/" replace />

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await login(form.username.trim(), form.password)
    } catch (err) {
      const status = err?.response?.status
      setError(status === 401 ? 'Wrong username or password, or the account is inactive.' : parseError(err).message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-[1.1fr_1fr]">
      <div className="relative hidden overflow-hidden bg-ink-900 lg:block">
        <div className="absolute -left-24 -top-24 size-96 rounded-full bg-brand-600/25 blur-3xl" />
        <div className="absolute -bottom-32 right-0 size-[28rem] rounded-full bg-accent-400/10 blur-3xl" />
        <div className="relative flex h-full flex-col justify-between p-12">
          <div className="flex items-center gap-3">
            <div className="grid size-10 place-items-center rounded-lg bg-brand-600 text-white"><GraduationCap className="size-5" /></div>
            <span className="text-lg font-semibold text-white">{APP_NAME}</span>
          </div>
          <div className="max-w-md">
            <h1 className="text-4xl font-semibold leading-tight tracking-tight text-white">
              One place for admissions, academics, accounts and people.
            </h1>
            <p className="mt-4 text-ink-300">Staff run the school here. Students and parents follow attendance, results and fees from their own portal.</p>
          </div>
          <div className="flex gap-6 text-sm text-ink-400">
            <span>Staff</span><span>·</span><span>Students</span><span>·</span><span>Parents</span>
          </div>
        </div>
      </div>

      <div className="flex items-center justify-center bg-white p-6">
        <form onSubmit={submit} className="w-full max-w-sm space-y-5">
          <div className="mb-8">
            <div className="mb-6 grid size-11 place-items-center rounded-lg bg-brand-600 text-white lg:hidden"><GraduationCap className="size-5" /></div>
            <h2 className="text-2xl font-semibold tracking-tight text-slate-900">Sign in</h2>
            <p className="mt-1 text-sm text-slate-500">Use the username and password your school gave you.</p>
          </div>

          {error && <div className="rounded-lg bg-rose-50 px-3 py-2.5 text-sm text-rose-700">{error}</div>}

          <Field label="Username">
            <Input
              autoFocus
              autoComplete="username"
              value={form.username}
              onChange={(e) => setForm({ ...form, username: e.target.value })}
              required
            />
          </Field>
          <Field label="Password">
            <div className="relative">
              <Input
                type={show ? 'text' : 'password'}
                autoComplete="current-password"
                className="pr-10"
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                required
              />
              <button
                type="button"
                onClick={() => setShow((s) => !s)}
                className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-1 text-slate-400 hover:text-slate-600"
                aria-label={show ? 'Hide password' : 'Show password'}
              >
                {show ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
              </button>
            </div>
          </Field>
          <Button type="submit" icon={LogIn} loading={loading} className="w-full py-2.5">Sign in</Button>
        </form>
      </div>
    </div>
  )
}
