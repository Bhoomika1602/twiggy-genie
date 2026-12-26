import { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

type Props = {
  city: string
  latitude: number | null
  longitude: number | null
  onChange: (lat: number, lng: number) => void
}

const CITY_CENTERS: Record<string, [number, number]> = {
  Bengaluru: [12.9716, 77.5946],
  Mumbai: [19.0760, 72.8777],
  Delhi: [28.6139, 77.2090],
  Hyderabad: [17.3850, 78.4867],
  Pune: [18.5204, 73.8567],
  Chennai: [13.0827, 80.2707],
}

export default function DeliveryLocationPicker({
  city,
  latitude,
  longitude,
  onChange,
}: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const mapRef = useRef<L.Map | null>(null)
  const markerRef = useRef<L.Marker | null>(null)
  const onChangeRef = useRef(onChange)

  onChangeRef.current = onChange

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return

    const map = L.map(containerRef.current).setView(
      CITY_CENTERS[city] || CITY_CENTERS.Bengaluru,
      12
    )

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 19,
    }).addTo(map)

    map.on('click', (event: L.LeafletMouseEvent) => {
      const { lat, lng } = event.latlng

      if (markerRef.current) {
        markerRef.current.setLatLng(event.latlng)
      } else {
        markerRef.current = L.marker(event.latlng, {
          draggable: true,
          icon: L.divIcon({
            className: '',
            html: '<div style="width:20px;height:20px;background:#f97316;border:3px solid white;border-radius:50%;box-shadow:0 1px 5px #555"></div>',
            iconSize: [20, 20],
            iconAnchor: [10, 10],
          }),
        }).addTo(map)

        markerRef.current.on('dragend', () => {
          const position = markerRef.current?.getLatLng()
          if (position) {
            onChangeRef.current(position.lat, position.lng)
          }
        })
      }

      onChangeRef.current(lat, lng)
    })

    mapRef.current = map

    return () => {
      map.remove()
      mapRef.current = null
      markerRef.current = null
    }
  }, [])

  useEffect(() => {
    const map = mapRef.current
    if (!map) return

    if (latitude != null && longitude != null) {
      const position: L.LatLngExpression = [latitude, longitude]

      if (markerRef.current) {
        markerRef.current.setLatLng(position)
      } else {
        markerRef.current = L.marker(position, {
          draggable: true,
          icon: L.divIcon({
            className: '',
            html: '<div style="width:20px;height:20px;background:#f97316;border:3px solid white;border-radius:50%;box-shadow:0 1px 5px #555"></div>',
            iconSize: [20, 20],
            iconAnchor: [10, 10],
          }),
        }).addTo(map)

        markerRef.current.on('dragend', () => {
          const location = markerRef.current?.getLatLng()
          if (location) {
            onChangeRef.current(location.lat, location.lng)
          }
        })
      }

      map.setView(position, 16)
    } else {
      if (markerRef.current) {
        markerRef.current.remove()
        markerRef.current = null
      }

      map.setView(
        CITY_CENTERS[city] || CITY_CENTERS.Bengaluru,
        12
      )
    }
  }, [city, latitude, longitude])

  return (
    <div>
      <div
        ref={containerRef}
        className="w-full rounded-xl border border-stone-200"
        style={{ height: 260 }}
      />
      <p className="text-xs text-stone-500 mt-2">
        Click the map to place your delivery pin. You can drag the pin to adjust it.
      </p>
    </div>
  )
}
