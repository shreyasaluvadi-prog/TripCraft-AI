import API_BASE_URL from './api'
const EVENTS_API_URL = `${API_BASE_URL}/api/events/search/`

// --------------------------------------------------
// EVENT TYPES
// --------------------------------------------------

export interface TripEvent {
  id: string
  title: string
  description: string | null
  category: string
  start: string | null
  end: string | null
  venue: string | null
  address: string | null
  city: string | null
  location: {
    latitude: number
    longitude: number
  } | null
  distance_km: number | null
  source: string
}

interface EventsApiResponse {
  status: 'success' | 'error'
  count?: number
  events?: TripEvent[]
  message?: string
  error?: string
}

// --------------------------------------------------
// SEARCH PARAMETERS
// --------------------------------------------------

export interface EventSearchParams {
  latitude: number
  longitude: number
  radius?: number
  days?: number
  category?: string
}

// --------------------------------------------------
// SEARCH EVENTS
// --------------------------------------------------

export async function searchEvents(
  params: EventSearchParams,
  signal?: AbortSignal,
): Promise<TripEvent[]> {
  const query = new URLSearchParams({
    latitude: String(params.latitude),
    longitude: String(params.longitude),
    radius: String(params.radius ?? 25),
    days: String(params.days ?? 30),
  })

  if (params.category) {
    query.set('category', params.category)
  }

  const response = await fetch(
    `${EVENTS_API_URL}?${query.toString()}`,
    {
      method: 'GET',
      headers: {
        Accept: 'application/json',
      },
      signal,
    },
  )

  let data: EventsApiResponse

  try {
    data = (await response.json()) as EventsApiResponse
  } catch {
    throw new Error('The events service returned an invalid response.')
  }

  if (!response.ok || data.status !== 'success') {
    throw new Error(
      data.message ||
        data.error ||
        'Unable to retrieve events right now.'
    )
  }

  if (!Array.isArray(data.events)) {
    throw new Error('The events response has an unexpected format.')
  }

  return data.events
}
