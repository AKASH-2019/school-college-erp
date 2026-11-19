import { useState } from 'react'
import { KeyRound } from 'lucide-react'
import api, { parseError } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { Badge, Button, Card, Field, Input, PageHeader, useToast } from '../components/ui'

function Row({ label, value }) {
  return (
    <div className="flex justify-between gap-4 py-2.5 text-sm">
      <span className="text-slate-500">{label}</span>
      <span className="text-right font-medium text-slate-800">{value || '—'}</span>
    </div>
  )
}

export default function AccountPage() {
  const { user } = useAuth()
  const toast = useToast()
  const [form, setForm] = useState({ old_password: '', new_password: '', confirm: '' })
  const [errors, setErrors] = useState({})
  const [saving, setSaving] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    if (form.new_password !== form.confirm) {
      setErrors({ confirm: "Passwords don't match." })
      return
    }
    setSaving(true)
    setErrors({})
    try {
      await api.post('/auth/change-password/', { old_password: form.old_password, new_password: form.new_password })
      toast('Password changed')
      setForm({ old_password: '', new_password: '', confirm: '' })
    } catch (err) {
      setErrors(parseError(err).fields)
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      <PageHeader title="My Account" subtitle="Your profile details and password." />
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-6">
          <h2 className="mb-2 font-semibold text-slate-900">Profile</h2>
          <div className="divide-y divide-slate-100">
            <Row label="Name" value={user.full_name} />
            <Row label="Username" value={`@${user.username}`} />
            <Row label="Account type" value={<Badge tone="blue">{user.user_type}</Badge>} />
            {user.role_name && <Row label="Role" value={user.role_name} />}
            <Row label="Email" value={user.email} />
            <Row label="Phone" value={user.phone} />
          </div>
        </Card>

        <Card className="p-6">
          <h2 className="mb-4 font-semibold text-slate-900">Change password</h2>
          <form onSubmit={submit} className="space-y-4">
            <Field label="Current password" error={errors.old_password}>
              <Input type="password" autoComplete="current-password" value={form.old_password} onChange={(e) => setForm({ ...form, old_password: e.target.value })} required />
            </Field>
            <Field label="New password" error={errors.new_password} hint="At least 6 characters">
              <Input type="password" autoComplete="new-password" value={form.new_password} onChange={(e) => setForm({ ...form, new_password: e.target.value })} required />
            </Field>
            <Field label="Confirm new password" error={errors.confirm}>
              <Input type="password" autoComplete="new-password" value={form.confirm} onChange={(e) => setForm({ ...form, confirm: e.target.value })} required />
            </Field>
            <Button type="submit" icon={KeyRound} loading={saving}>Update password</Button>
          </form>
        </Card>
      </div>
    </>
  )
}
