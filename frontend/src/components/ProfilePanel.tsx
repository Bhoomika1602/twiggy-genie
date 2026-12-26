import { useEffect, useState, type FormEvent } from 'react'
import DeliveryLocationPicker from './DeliveryLocationPicker'

const API = 'http://127.0.0.1:8000'

type Profile = {
  email: string | null
  diet: string
  allergens: string[]
  city: string
  budget: number
  address: string | null
  address_lat: number | null
  address_lng: number | null
}

type Props = {
  token: string
  onClose: () => void
}

export default function ProfilePanel({ token, onClose }: Props) {
  const [profile, setProfile] = useState<Profile | null>(null)
  const [allergens, setAllergens] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  useEffect(() => {
    async function loadProfile() {
      try {
        const response = await fetch(`${API}/api/profile`, {
          headers: { Authorization: `Bearer ${token}` },
        })

        if (!response.ok) throw new Error('Could not load profile')

        const data: Profile = await response.json()
        setProfile(data)
        setAllergens(data.allergens.join(', '))
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load profile')
      } finally {
        setLoading(false)
      }
    }

    loadProfile()
  }, [token])

  function updateField<K extends keyof Profile>(field: K, value: Profile[K]) {
    setProfile(current => {
      if (!current) return current

      const updated = { ...current, [field]: value }

      if (field === 'city' && value !== current.city) {
        updated.address_lat = null
        updated.address_lng = null
      }

      return updated
    })
  }

  async function saveProfile(e: FormEvent) {
    e.preventDefault()
    if (!profile) return

    if (profile.address?.trim() && (
      profile.address_lat == null || profile.address_lng == null
    )) {
      setError('Please select your delivery location on the map before saving.')
      return
    }

    setSaving(true)
    setError('')
    setSuccess('')

    try {
      const response = await fetch(`${API}/api/profile`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          diet: profile.diet,
          allergens: allergens.split(',').map(x => x.trim()).filter(Boolean),
          city: profile.city,
          budget: profile.budget,
          address: profile.address,
          address_lat: profile.address_lat,
          address_lng: profile.address_lng,
        }),
      })

      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Profile update failed')

      setProfile(data)
      setAllergens(data.allergens.join(', '))
      setSuccess('Profile and delivery location saved successfully!')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save profile')
    } finally {
      setSaving(false)
    }
  }

  const fieldClass =
    'w-full mt-1.5 border border-stone-200 rounded-xl px-3 py-2.5 outline-none focus:border-orange-400'

  return (
    <div className="fixed inset-0 z-50 bg-black/30 flex justify-end">
      <div className="w-full max-w-md bg-white h-full overflow-y-auto p-6 shadow-xl">
        <div className="flex items-center justify-between mb-7">
          <div>
            <h2 className="text-xl font-bold">My Profile</h2>
            <p className="text-sm text-stone-500">
              Your food preferences and delivery details
            </p>
          </div>
          <button onClick={onClose} className="text-stone-500 text-2xl">
            ×
          </button>
        </div>

        {loading ? (
          <p className="text-sm text-stone-500">Loading profile...</p>
        ) : profile ? (
          <form onSubmit={saveProfile} className="space-y-5">
            <div>
              <label className="text-sm font-medium">Email</label>
              <input
                value={profile.email || ''}
                disabled
                className={`${fieldClass} bg-stone-50 text-stone-500`}
              />
            </div>

            <div>
              <label className="text-sm font-medium">Dietary preference</label>
              <select
                value={profile.diet}
                onChange={e => updateField('diet', e.target.value)}
                className={fieldClass}
              >
                <option value="veg">Vegetarian</option>
                <option value="jain">Jain</option>
                <option value="eggetarian">Eggetarian</option>
                <option value="nonveg">Non-vegetarian</option>
              </select>
            </div>

            <div>
              <label className="text-sm font-medium">
                Allergens (comma separated)
              </label>
              <input
                value={allergens}
                onChange={e => setAllergens(e.target.value)}
                className={fieldClass}
                placeholder="Peanuts, dairy"
              />
            </div>

            <div>
              <label className="text-sm font-medium">City</label>
              <select
                value={profile.city}
                onChange={e => updateField('city', e.target.value)}
                className={fieldClass}
              >
                <option value="Bengaluru">Bengaluru</option>
                <option value="Mumbai">Mumbai</option>
                <option value="Delhi">Delhi</option>
                <option value="Hyderabad">Hyderabad</option>
                <option value="Pune">Pune</option>
                <option value="Chennai">Chennai</option>
              </select>
            </div>

            <div>
              <label className="text-sm font-medium">
                Default food budget (₹)
              </label>
              <input
                type="number"
                min="0"
                value={profile.budget}
                onChange={e => updateField('budget', Number(e.target.value))}
                required
                className={fieldClass}
              />
            </div>

            <div>
              <label className="text-sm font-medium">
                Saved delivery address
              </label>
              <textarea
                value={profile.address || ''}
                onChange={e => {
                  setProfile(current => current ? {
                    ...current,
                    address: e.target.value,
                    address_lat: null,
                    address_lng: null,
                  } : current)
                }}
                rows={3}
                className={fieldClass}
                placeholder="Flat, street, area, city, PIN code"
              />
            </div>

            <div>
              <label className="text-sm font-medium block mb-2">
                Pin your delivery location
              </label>
              <DeliveryLocationPicker
                city={profile.city}
                latitude={profile.address_lat}
                longitude={profile.address_lng}
                onChange={(lat, lng) => {
                  setProfile(current => current ? {
                    ...current,
                    address_lat: lat,
                    address_lng: lng,
                  } : current)
                  setError('')
                  setSuccess('')
                }}
              />
            </div>

            {profile.address_lat != null && profile.address_lng != null && (
              <p className="text-xs text-emerald-700">
                Selected coordinates: {profile.address_lat.toFixed(6)}, {profile.address_lng.toFixed(6)}
              </p>
            )}

            {error && <p className="text-sm text-red-600">{error}</p>}
            {success && <p className="text-sm text-emerald-600">{success}</p>}

            <button
              disabled={saving}
              className="w-full bg-orange-500 hover:bg-orange-600 disabled:bg-stone-300 text-white rounded-xl py-3 font-semibold"
            >
              {saving ? 'Saving...' : 'Save profile'}
            </button>
          </form>
        ) : (
          <p className="text-sm text-red-600">
            {error || 'Profile unavailable'}
          </p>
        )}
      </div>
    </div>
  )
}
