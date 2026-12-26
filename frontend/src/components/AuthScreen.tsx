
import { useState } from 'react'

type Props = {
  onAuthenticated: (token: string) => void
}

const API = 'http://127.0.0.1:8000'

export default function AuthScreen({ onAuthenticated }: Props) {
  const [mode, setMode] = useState<'login' | 'signup'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [diet, setDiet] = useState('veg')
  const [city, setCity] = useState('Bengaluru')
  const [budget, setBudget] = useState('500')
  const [allergens, setAllergens] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setError('')
    setLoading(true)

    try {
      const endpoint = mode === 'login'
        ? '/api/auth/login'
        : '/api/auth/signup'

      const payload = mode === 'login'
        ? { email, password }
        : {
            email,
            password,
            diet,
            city,
            budget: Number(budget),
            allergens: allergens
              .split(',')
              .map(item => item.trim())
              .filter(Boolean),
          }

      const response = await fetch(`${API}${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Authentication failed')
      }

      onAuthenticated(data.access_token)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#faf8f5] flex items-center justify-center p-5">
      <form
        onSubmit={submit}
        className="w-full max-w-md bg-white rounded-3xl border border-stone-200 shadow-sm p-8"
      >
        <div className="text-center mb-7">
          <div className="w-14 h-14 mx-auto rounded-2xl bg-orange-500 text-white flex items-center justify-center text-2xl mb-4">
            🍲
          </div>
          <h1 className="text-2xl font-bold">Twiggy Genie</h1>
          <p className="text-sm text-stone-500 mt-2">
            {mode === 'login'
              ? 'Welcome back! Sign in to continue.'
              : 'Create your account and tell us what you love.'}
          </p>
        </div>

        <div className="flex bg-stone-100 rounded-xl p-1 mb-6">
          <button
            type="button"
            onClick={() => { setMode('login'); setError('') }}
            className={`flex-1 py-2 rounded-lg text-sm font-semibold ${
              mode === 'login' ? 'bg-white shadow-sm' : 'text-stone-500'
            }`}
          >
            Login
          </button>
          <button
            type="button"
            onClick={() => { setMode('signup'); setError('') }}
            className={`flex-1 py-2 rounded-lg text-sm font-semibold ${
              mode === 'signup' ? 'bg-white shadow-sm' : 'text-stone-500'
            }`}
          >
            Sign up
          </button>
        </div>

        <div className="space-y-4">
          <label className="block text-sm font-medium">
            Email
            <input
              type="email"
              required
              value={email}
              onChange={e => setEmail(e.target.value)}
              className="w-full mt-1.5 border border-stone-200 rounded-xl px-3 py-3 outline-none focus:border-orange-400"
              placeholder="you@example.com"
            />
          </label>

          <label className="block text-sm font-medium">
            Password
            <input
              type="password"
              required
              minLength={mode === 'signup' ? 8 : 1}
              value={password}
              onChange={e => setPassword(e.target.value)}
              className="w-full mt-1.5 border border-stone-200 rounded-xl px-3 py-3 outline-none focus:border-orange-400"
              placeholder={mode === 'signup' ? 'At least 8 characters' : 'Your password'}
            />
          </label>

          {mode === 'signup' && (
            <>
              <label className="block text-sm font-medium">
                Dietary preference
                <select
                  value={diet}
                  onChange={e => setDiet(e.target.value)}
                  className="w-full mt-1.5 border border-stone-200 rounded-xl px-3 py-3 bg-white"
                >
                  <option value="veg">Vegetarian</option>
                  <option value="jain">Jain</option>
                  <option value="eggetarian">Eggetarian</option>
                  <option value="nonveg">Non-vegetarian</option>
                </select>
              </label>

              <label className="block text-sm font-medium">
                Allergens (comma separated)
                <input
                  value={allergens}
                  onChange={e => setAllergens(e.target.value)}
                  className="w-full mt-1.5 border border-stone-200 rounded-xl px-3 py-3"
                  placeholder="Peanuts, dairy"
                />
              </label>

              <div className="grid grid-cols-2 gap-3">
                <label className="block text-sm font-medium">
                  City
                  <input
                    required
                    value={city}
                    onChange={e => setCity(e.target.value)}
                    className="w-full mt-1.5 border border-stone-200 rounded-xl px-3 py-3"
                  />
                </label>
                <label className="block text-sm font-medium">
                  Budget (₹)
                  <input
                    type="number"
                    min="0"
                    required
                    value={budget}
                    onChange={e => setBudget(e.target.value)}
                    className="w-full mt-1.5 border border-stone-200 rounded-xl px-3 py-3"
                  />
                </label>
              </div>
            </>
          )}
        </div>

        {error && (
          <p className="text-sm text-red-600 bg-red-50 rounded-xl p-3 mt-4">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={loading}
          className="w-full mt-6 bg-orange-500 hover:bg-orange-600 disabled:bg-stone-300 text-white rounded-xl py-3 font-semibold"
        >
          {loading ? 'Please wait...' : mode === 'login' ? 'Login' : 'Create account'}
        </button>

        <p className="text-xs text-stone-400 text-center mt-5">
          Your food preferences help Genie find suitable meals.
        </p>
      </form>
    </div>
  )
}
