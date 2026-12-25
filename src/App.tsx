
import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from 'react'

import API_BASE_URL from './services/api'
import ReactMarkdown from 'react-markdown'
import './App.css'
import AuthScreen from './components/AuthScreen'
import {
  searchEvents,
  type TripEvent,
} from './services/events'

import {
  logout,
  getAccessToken,
  restoreSession,
  authenticatedFetch,
} from './services/auth'

// --------------------------------------------------
// API CONFIGURATION
// --------------------------------------------------

// --------------------------------------------------
// API CONFIGURATION
// --------------------------------------------------

const API_URL = `${API_BASE_URL}/api/health/`

const MOVIES_SEARCH_API_URL =
  `${API_BASE_URL}/api/movies/search/`

const TMDB_DISCOVER_API_URL =
  `${API_BASE_URL}/api/movies/discover/`

const TMDB_SEARCH_API_URL =
  `${API_BASE_URL}/api/movies/tmdb/search/`

const TMDB_MOVIE_DETAILS_API_URL =
  `${API_BASE_URL}/api/movies/`

const TRIP_COMPANION_API_URL =
  `${API_BASE_URL}/api/companion/chat/`

const PLACE_SEARCH_API_URL =
  `${API_BASE_URL}/api/places/search/`

const NEARBY_PLACES_API_URL =
  `${API_BASE_URL}/api/places/nearby/`

const PLAN_API_URL =
  `${API_BASE_URL}/api/plan/`

const BUDGET_PLAN_API_URL =
  `${API_BASE_URL}/api/plan/budget/`

const SAVED_TRIPS_API_URL =
  `${API_BASE_URL}/api/auth/saved-trips/`

const PLACE_ENRICHMENT_API_URL =
  `${API_BASE_URL}/api/places/enrich/`

const FOOD_PLACES_API_URL =
  `${API_BASE_URL}/api/places/food/`

// --------------------------------------------------
// TYPES
// --------------------------------------------------

type PlaceImageAttribution = {
  artist?: string | null
  license?: string | null
  license_url?: string | null
  artist_url?: string | null
}

type PlaceSearchResult = {
  name: string
  address: string
  latitude: string | number
  longitude: string | number
  category: string
  city: string
  country: string
  source: string
  source_url: string
  wikidata?: string | null
  wikipedia?: string | null
  image_url?: string | null
  description?: string | null
  image_attribution?: PlaceImageAttribution | null
  description_source?: string | null
  opening_hours?: string | null
  website?: string | null
  phone?: string | null
  wheelchair?: string | null
  fee?: string | null
}

type PlaceSearchResponse = {
  status: string
  source: string
  cached: boolean
  count: number
  results: PlaceSearchResult[]
  error?: string
}

type NearbyPlace = {
  name: string
  latitude: number
  longitude: number
  category: string
  distance_metres: number
  source: string
  source_url: string
  wikidata?: string | null
  wikipedia?: string | null
}

type NearbyPlacesResponse = {
  status: string
  count: number
  results: NearbyPlace[]
  message?: string
  error?: string
}

type EnrichedNearbyPlace = {
  image_url?: string | null
  description?: string | null
  image_attribution?: PlaceImageAttribution | null
  description_source?: string | null
}

type PlaceEnrichmentResponse = {
  status: string
  result: EnrichedNearbyPlace
  error?: string
}

type FoodPlace = {
  name: string
  latitude: number
  longitude: number
  category: string
  distance_metres: number
  cuisine: string | null
  opening_hours: string | null
  website: string | null
  phone: string | null
  outdoor_seating: boolean | null
  takeaway: boolean | null
  delivery: boolean | null
  source: string
  source_url: string
  price_status: string
  price: number | null
}

type FoodPlacesResponse = {
  status: string
  count: number
  results: FoodPlace[]
  message?: string
  error?: string
}

type FoodCategory =
  | 'All'
  | 'Restaurants'
  | 'Cafés'
  | 'Fast food'
  | 'Bakeries'
  | 'Ice cream'

type User = {
  id: number
  username: string
  email: string
}

type Activity = {
  id: number
  time: string
  title: string
  category: string
  cost: number | null
  duration: string
  costStatus?: string
  costSource?: string
  costConfidence?: string
  costExplanation?: string
  priority?: 'essential' | 'preferred' | 'optional'
  requested?: boolean
  reason?: string
}

type ApiActivity = {
  name: string
  time: string
  estimated_cost: number | null
  type: string
  cost_status?: string
  cost_source?: string
  cost_confidence?: string
  cost_explanation?: string
  priority?: 'essential' | 'preferred' | 'optional'
  requested?: boolean
  reason?: string
}

type PlanResponse = {
  status: string
  destination: string
  budget: number
  trip_request: string
  activities: ApiActivity[]
  generated_activities?: ApiActivity[]
  requested_activities?: ApiActivity[]
  excluded_activities?: ApiActivity[]
  estimated_total: number | null
  remaining_budget: number | null
  over_budget?: boolean | null
  requires_user_action: boolean
  data_type: string
  planning_note?: string
  message: string
  sources?: string[]
  retrieved_chunks?: number
  mode?: string
  error?: string
}

type BudgetPlanActivity = {
  name: string
  estimated_cost: number | null
  time?: string
  type?: string
  priority: 'essential' | 'preferred' | 'optional'
  priority_score: number
  requested: boolean
  reason: string
  cost_status?: string
  cost_source?: string
  cost_confidence?: string
  cost_explanation?: string
}

type BudgetPlanResponse = {
  status: string
  activities: BudgetPlanActivity[]
  excluded_activities: BudgetPlanActivity[]
  budget: number
  estimated_total: number | null
  remaining_budget: number | null
  planning_note: string
  requires_user_action: boolean
  requested_activities: BudgetPlanActivity[]
  message: string
  error?: string
}

type SavedTrip = {
  id: number
  title: string
  destination: string
  user_request: string
  budget: number
  estimated_total: number | null
  activities: {
    name: string
    time?: string
    estimated_cost: number | null
    type?: string
    cost_status?: string
    cost_source?: string
    cost_confidence?: string
    cost_explanation?: string
    priority?: 'essential' | 'preferred' | 'optional'
    requested?: boolean
    reason?: string
  }[]
  created_at: string
  updated_at: string
}

type TripCompanionResponse = {
  reply?: string
  source?: string
  sources?: string[]
  retrieved_chunks?: number
  mode?: 'RAG' | 'FALLBACK'
  error?: string
  code?: string
}

// --------------------------------------------------
// SUGGESTIONS
// --------------------------------------------------

const suggestions = [
  {
    label: '🎉 Dandiya night',
    prompt: 'Plan a Dandiya night',
  },
  {
    label: '☀️ Weekend plans',
    prompt: 'Plan a fun weekend',
  },
  {
    label: '🍜 Food trail',
    prompt: 'Plan a food trail',
  },
  {
    label: '🎬 Movie + dinner',
    prompt: 'Plan a movie and dinner',
  },
]

// --------------------------------------------------
// HELPER FUNCTIONS
// --------------------------------------------------

async function readJson<T>(response: Response): Promise<T> {
  const responseText = await response.text()

  if (!responseText.trim()) {
    return {} as T
  }

  try {
    return JSON.parse(responseText) as T
  } catch {
    throw new Error(
      'The server returned an invalid response. Please check your Django API.'
    )
  }
}

function getErrorMessage(
  error: unknown,
  fallback: string
): string {
  return error instanceof Error ? error.message : fallback
}

function getAuthHeaders(): HeadersInit {
  return {
    Authorization: `Bearer ${getAccessToken() ?? ''}`,
  }
}

function getJsonAuthHeaders(): HeadersInit {
  return {
    'Content-Type': 'application/json',
    Authorization: `Bearer ${getAccessToken() ?? ''}`,
  }
}

function extractBudget(message: string): number | null {
  const match = message.match(
    /₹\s*([\d,]+)|(?:under|below|within|less than|up to|upto|maximum|max|budget(?:\s+of)?)\s*₹?\s*([\d,]+)|\b([\d,]+)\s*rupees?\b/i
  )

  if (!match) return null

  const amount = Number(
    (match[1] || match[2] || match[3]).replace(/,/g, '')
  )

  return Number.isFinite(amount) && amount > 0
    ? amount
    : null
}

function formatCurrency(amount: number): string {
  return `₹${amount.toLocaleString('en-IN')}`
}

function scrollToSection(id: string) {
  document.getElementById(id)?.scrollIntoView({
    behavior: 'smooth',
    block: 'start',
  })
}

function isValidCost(cost: number | null): boolean {
  return (
    cost === null ||
    (Number.isFinite(Number(cost)) && Number(cost) >= 0)
  )
}

function normalizePlaceCoordinates(
  place: PlaceSearchResult
): PlaceSearchResult | null {
  const latitude =
    typeof place.latitude === 'string' && !place.latitude.trim()
      ? NaN
      : Number(place.latitude)

  const longitude =
    typeof place.longitude === 'string' && !place.longitude.trim()
      ? NaN
      : Number(place.longitude)

  if (
    !Number.isFinite(latitude) ||
    !Number.isFinite(longitude) ||
    latitude < -90 ||
    latitude > 90 ||
    longitude < -180 ||
    longitude > 180
  ) {
    return null
  }

  return {
    ...place,
    latitude,
    longitude,
  }
}

// GeolocationPositionError is treated as a browser error object.
// Check its structure instead of using instanceof, which may not
// be available as a runtime constructor in every browser.

function isGeolocationError(
  error: unknown
): error is GeolocationPositionError {
  return (
    typeof error === 'object' &&
    error !== null &&
    'code' in error &&
    typeof error.code === 'number'
  )
}

function convertApiActivities(
  activities: ApiActivity[]
): Activity[] {
  return activities.map((activity, index) => ({
    id: Date.now() + index,
    title: activity.name,
    time: activity.time || 'Flexible',
    category: activity.type || 'Activity',
    cost: activity.estimated_cost,
    duration: 'Flexible',

    costStatus:
      activity.cost_status ||
      (activity.estimated_cost === null
        ? 'unknown'
        : 'estimated'),

    costSource:
      activity.cost_source ||
      (activity.estimated_cost === null
        ? 'unavailable'
        : 'unknown'),

    costConfidence: activity.cost_confidence || 'unknown',

    costExplanation:
      activity.cost_explanation ||
      'This cost has not been independently verified.',

    priority: activity.priority,
    requested: activity.requested,
    reason: activity.reason,
  }))
}


function convertBudgetActivities(
  activities: BudgetPlanActivity[]
): Activity[] {
  return activities.map((activity, index) => ({
    id: Date.now() + index,
    time: activity.time || 'Time not specified',
    title: activity.name,
    category: activity.type || 'Activity',
    cost: activity.estimated_cost,
    duration: 'As required',

    costStatus:
      activity.cost_status ??
      (activity.estimated_cost === null
        ? 'unknown'
        : 'estimated'),

    costSource:
      activity.cost_source ??
      (activity.estimated_cost === null
        ? 'unavailable'
        : 'ai_estimate'),

    costConfidence:
      activity.cost_confidence ??
      (activity.estimated_cost === null
        ? 'none'
        : 'low'),

    costExplanation:
      activity.cost_explanation ??
      (activity.estimated_cost === null
        ? 'A reliable cost is not available. Confirm before finalizing.'
        : 'This is an AI-generated estimate, not a verified current price.'),
  }))
}


// --------------------------------------------------
// BACKEND STATUS
// --------------------------------------------------

function useBackendStatus() {
  const [backendStatus, setBackendStatus] =
    useState('Checking...')

  useEffect(() => {
    let isMounted = true

    fetch(API_URL)
      .then((response) => {
        if (!response.ok) {
          throw new Error('Backend request failed')
        }

        return response.json()
      })
      .then((data) => {
        if (isMounted) {
          setBackendStatus(
            data.status === 'success'
              ? 'Connected'
              : 'Unavailable'
          )
        }
      })
      .catch(() => {
        if (isMounted) {
          setBackendStatus('Disconnected')
        }
      })

    return () => {
      isMounted = false
    }
  }, [])

  return backendStatus
}

function getNearbyPlaceKey(place: NearbyPlace): string {
  return `${place.latitude},${place.longitude}`
}

// --------------------------------------------------
// DASHBOARD
// --------------------------------------------------
function Dashboard({
  user,
  onLogout,
}: {
  user: User
  onLogout: () => void
}) {
  
  const backendStatus = useBackendStatus()
  const [activeSection, setActiveSection] = useState('home')
  
  // Food discovery state
  const [isFoodSectionOpen, setIsFoodSectionOpen] =
    useState(false)
  // Events & festivals discovery state
  const [isEventsSectionOpen, setIsEventsSectionOpen] =
    useState(false)
const [isMoviesSectionOpen, setIsMoviesSectionOpen] =
  useState(false)
  // Movies & cinema outing planner
const [movieSearch, setMovieSearch] = useState('')
const [movieGenre] = useState('Any genre')
const [movieOutingType, setMovieOutingType] =
  useState('Movie + Dinner')


type TMDBMovie = {
  id: number
  title: string
  original_title: string
  overview: string
  poster: string | null
  backdrop: string | null
  release_date: string
  rating: number | null
  vote_count: number
  language: string
  genre_ids: number[]
  genres: string[]
  popularity: number | null
  adult: boolean
  source: string
}

type TMDBMovieDetails = TMDBMovie & {
  runtime: number | null
  status: string
  budget: number
  revenue: number
  trailers: {
    name: string
    site: string
    key: string
    type: string
    official: boolean
    url: string | null
  }[]
}


// --------------------------------------------------
// MOVIE DISCOVERY STATE
// --------------------------------------------------

const [movies, setMovies] = useState<
  {
    title: string
    year: string
    imdb_id: string
    type: string
    poster: string | null
    source: string
  }[]
>([])

const [isLoadingMovies, setIsLoadingMovies] = useState(false)
const [movieError, setMovieError] = useState('')
const [moviePage, setMoviePage] = useState(1)
const [movieTotalResults, setMovieTotalResults] = useState(0)
const [hasSearchedMovies, setHasSearchedMovies] = useState(false)

// --------------------------------------------------
// TMDB MOVIE DISCOVERY STATE
// --------------------------------------------------

const [tmdbMovies, setTmdbMovies] = useState<TMDBMovie[]>([])

const [tmdbCategory, setTmdbCategory] = useState<
  'now_playing' | 'upcoming' | 'popular'
>('now_playing')

const [tmdbPage, setTmdbPage] = useState(1)
const [tmdbTotalPages, setTmdbTotalPages] = useState(1)
const [tmdbTotalResults, setTmdbTotalResults] = useState(0)

const [isLoadingTMDB, setIsLoadingTMDB] = useState(false)
const [tmdbError, setTmdbError] = useState('')

// TMDB movie details

const [selectedTMDBMovie, setSelectedTMDBMovie] =
  useState<TMDBMovieDetails | null>(null)

const [isLoadingMovieDetails, setIsLoadingMovieDetails] =
  useState(false)

const [movieDetailsError, setMovieDetailsError] = useState('')

// Scroll to movie details after selecting a movie.
useEffect(() => {
  if (!selectedTMDBMovie) return

  document
    .getElementById('tmdb-movie-details')
    ?.scrollIntoView({
      behavior: 'smooth',
      block: 'start',
    })
}, [selectedTMDBMovie])

  // --------------------------------------------------
// EVENTS DISCOVERY STATE
// --------------------------------------------------

  const [events, setEvents] = useState<TripEvent[]>([])
  const [isLoadingEvents, setIsLoadingEvents] = useState(false)
  const [eventError, setEventError] = useState('')
  const [eventCategory, setEventCategory] = useState('')
  const [eventRadius, setEventRadius] = useState(25)
  const [eventDays, setEventDays] = useState(30)
  const [hasSearchedEvents, setHasSearchedEvents] = useState(false)

  // ------------------------------------------------
  // SECTION NAVIGATION
  // ------------------------------------------------

  useEffect(() => {
    const sectionIds = [
      'home',
      'events',
      'itinerary',
      'saved-trips',
      'budget',
      'companion',
    ]

    const observer = new IntersectionObserver(
      (entries) => {
        const visibleSections = entries
          .filter((entry) => entry.isIntersecting)
          .sort(
            (a, b) =>
              b.intersectionRatio - a.intersectionRatio
          )

        if (visibleSections.length > 0) {
          setActiveSection(visibleSections[0].target.id)
        }
      },
      {
        rootMargin: '-15% 0px -65% 0px',
        threshold: [0, 0.1, 0.25, 0.5],
      }
    )

    sectionIds.forEach((id) => {
      const section = document.getElementById(id)
      if (section) observer.observe(section)
    })

    return () => observer.disconnect()
  }, [])

  // ------------------------------------------------
  // FOOD DISCOVERY AUTO-SCROLL
  // ------------------------------------------------

  useEffect(() => {
    if (!isFoodSectionOpen) return

    const frameId = requestAnimationFrame(() => {
      document.getElementById('food-discovery')?.scrollIntoView({
        behavior: 'smooth',
        block: 'start',
      })
    })

    return () => cancelAnimationFrame(frameId)
  }, [isFoodSectionOpen])


// Automatically scroll to Events & Festivals
useEffect(() => {
  if (!isEventsSectionOpen) return

  const frameId = requestAnimationFrame(() => {
    document.getElementById('events-discovery')?.scrollIntoView({
      behavior: 'smooth',
      block: 'start',
    })
  })

  return () => cancelAnimationFrame(frameId)
}, [isEventsSectionOpen])

// Automatically scroll to Movies & Entertainment
useEffect(() => {
  if (!isMoviesSectionOpen) return

  const frameId = requestAnimationFrame(() => {
    document.getElementById('movies-discovery')?.scrollIntoView({
      behavior: 'smooth',
      block: 'start',
    })
  })

  return () => cancelAnimationFrame(frameId)
}, [isMoviesSectionOpen])


  // ------------------------------------------------
  // PLACE SEARCH STATE
  // ------------------------------------------------

  const [placeQuery, setPlaceQuery] = useState('')
  const [places, setPlaces] = useState<PlaceSearchResult[]>([])
  const [selectedPlace, setSelectedPlace] =
    useState<PlaceSearchResult | null>(null)

  // ------------------------------------------------
  // TRIP PLANNING STATE
  // ------------------------------------------------

  const [prompt, setPrompt] = useState('')
  const [tripRequest, setTripRequest] = useState('')
  const [destination, setDestination] = useState('Hyderabad')
  const [planDestination, setPlanDestination] = useState('')
  const [budget, setBudget] = useState(2000)
  const [activities, setActivities] = useState<Activity[]>([])
  const [planDataType, setPlanDataType] = useState('')

  // ------------------------------------------------
  // NEARBY PLACES STATE
  // ------------------------------------------------

  const [nearbyPlaces, setNearbyPlaces] =
    useState<NearbyPlace[]>([])

  const [isLoadingNearbyPlaces, setIsLoadingNearbyPlaces] =
    useState(false)

  const [nearbyPlacesError, setNearbyPlacesError] =
    useState('')

  const [isSearchingPlaces, setIsSearchingPlaces] =
    useState(false)

  const [placeSearchError, setPlaceSearchError] = useState('')
  const [hasSearchedPlaces, setHasSearchedPlaces] =
    useState(false)

  const [failedPlaceImages, setFailedPlaceImages] =
    useState<Set<string>>(() => new Set())

  const handlePlaceImageError = (imageUrl?: string | null) => {
    if (!imageUrl) return

    setFailedPlaceImages((previous) => {
      const updated = new Set(previous)
      updated.add(imageUrl)
      return updated
    })
  }

  const [selectedNearbyPlace, setSelectedNearbyPlace] =
    useState<NearbyPlace | null>(null)

  const [enrichedNearbyPlaces, setEnrichedNearbyPlaces] =
    useState<Record<string, EnrichedNearbyPlace>>({})

  const [isEnrichingNearbyPlace, setIsEnrichingNearbyPlace] =
    useState(false)

  const [nearbyEnrichmentError, setNearbyEnrichmentError] =
    useState('')

  // ------------------------------------------------
  // FOOD & CAFÉS DISCOVERY STATE
  // ------------------------------------------------
const [foodPlaces, setFoodPlaces] = useState<FoodPlace[]>([])
const [isLoadingFoodPlaces, setIsLoadingFoodPlaces] =
  useState(false)
const [foodPlacesError, setFoodPlacesError] = useState('')
const [hasLoadedFoodPlaces, setHasLoadedFoodPlaces] =
  useState(false)

const [foodSearch, setFoodSearch] = useState('')
const [foodCategory, setFoodCategory] =
  useState<FoodCategory>('All')

  // ------------------------------------------------
  // LOAD NEARBY PLACES WHEN A PLACE IS SELECTED
  // ------------------------------------------------


useEffect(() => {
  if (!selectedPlace) {
    setNearbyPlaces([])
    setNearbyPlacesError('')
    setIsLoadingNearbyPlaces(false)
    return
  }

  // Capture the selected place before starting async work.
  const place = selectedPlace
  const controller = new AbortController()

  async function loadNearbyPlaces() {
    setIsLoadingNearbyPlaces(true)
    setNearbyPlaces([])
    setNearbyPlacesError('')

    try {
      const params = new URLSearchParams({
        latitude: String(place.latitude),
        longitude: String(place.longitude),
        place_name: place.name,
      })

      const response = await fetch(
        `${NEARBY_PLACES_API_URL}?${params.toString()}`,
        {
          signal: controller.signal,
        }
      )

      const data =
        await readJson<NearbyPlacesResponse>(response)

      if (!response.ok) {
        throw new Error(
          data.message ||
            data.error ||
            'Unable to load nearby attractions.'
        )
      }

      if (!Array.isArray(data.results)) {
        throw new Error(
          'The nearby places API returned an unexpected response.'
        )
      }

      setNearbyPlaces(data.results)
    } catch (error) {
      if (
        error instanceof Error &&
        error.name === 'AbortError'
      ) {
        return
      }

      setNearbyPlacesError(
        getErrorMessage(
          error,
          'Unable to load nearby attractions.'
        )
      )
    } finally {
      if (!controller.signal.aborted) {
        setIsLoadingNearbyPlaces(false)
      }
    }
  }

  void loadNearbyPlaces()

  return () => {
    controller.abort()
  }
}, [selectedPlace])


  // ------------------------------------------------
  // LOAD ADDITIONAL NEARBY PLACE INFORMATION
  // ------------------------------------------------


useEffect(() => {
  if (!selectedNearbyPlace) {
    setIsEnrichingNearbyPlace(false)
    setNearbyEnrichmentError('')
    return
  }

  // Capture state values before starting async work.
  const place = selectedNearbyPlace
  const city = selectedPlace?.city || destination

  const placeKey = getNearbyPlaceKey(place)

  if (enrichedNearbyPlaces[placeKey]) {
    setNearbyEnrichmentError('')
    setIsEnrichingNearbyPlace(false)
    return
  }

  const controller = new AbortController()

  async function loadPlaceEnrichment() {
    setIsEnrichingNearbyPlace(true)
    setNearbyEnrichmentError('')

    try {
      const response = await fetch(
        PLACE_ENRICHMENT_API_URL,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            name: place.name,
            city,
            wikidata: place.wikidata || null,
            wikipedia: place.wikipedia || null,
          }),
          signal: controller.signal,
        }
      )

      const data =
        await readJson<PlaceEnrichmentResponse>(response)

      if (!response.ok) {
        throw new Error(
          data.error || 'Unable to load place details.'
        )
      }

      if (!data.result || typeof data.result !== 'object') {
        throw new Error(
          'The enrichment API returned an unexpected response.'
        )
      }

      setEnrichedNearbyPlaces((previous) => ({
        ...previous,
        [placeKey]: data.result,
      }))
    } catch (error) {
      if (
        error instanceof Error &&
        error.name === 'AbortError'
      ) {
        return
      }

      setNearbyEnrichmentError(
        getErrorMessage(
          error,
          'Unable to load additional place information.'
        )
      )
    } finally {
      if (!controller.signal.aborted) {
        setIsEnrichingNearbyPlace(false)
      }
    }
  }

  void loadPlaceEnrichment()

  return () => {
    controller.abort()
  }
}, [
  selectedNearbyPlace,
  selectedPlace,
  destination,
  enrichedNearbyPlaces,
])


  // ------------------------------------------------
  // SAVED TRIPS STATE
  // ------------------------------------------------

  const [saved, setSaved] = useState(false)
  const [savedTrips, setSavedTrips] = useState<SavedTrip[]>([])
  const [activeSavedTripId, setActiveSavedTripId] =
    useState<number | null>(null)

  const [isSaving, setIsSaving] = useState(false)
  const [isLoadingTrips, setIsLoadingTrips] = useState(false)

  // ------------------------------------------------
  // CHAT STATE
  // ------------------------------------------------

  const [chatMessage, setChatMessage] = useState('')
  const [chatReplies, setChatReplies] = useState<string[]>([])
  const [isChatLoading, setIsChatLoading] = useState(false)

  // ------------------------------------------------
  // ACTIVITY FORM STATE
  // ------------------------------------------------

  const [newActivity, setNewActivity] = useState('')
  const [newTime, setNewTime] = useState('')
  const [newCost, setNewCost] = useState('')
  const [showAddActivity, setShowAddActivity] = useState(false)
  const [editingActivityId, setEditingActivityId] = useState<number | null>(null)
  const [editActivityTitle, setEditActivityTitle] = useState('')
  const [editActivityTime, setEditActivityTime] = useState('')
  const [editActivityCategory, setEditActivityCategory] = useState('')
  const [editActivityDuration, setEditActivityDuration] = useState('')

  // ------------------------------------------------
  // CONFIRM UNKNOWN ACTIVITY COSTS
  // ------------------------------------------------

  const [costEdits, setCostEdits] = useState<
    Record<number, string>
  >({})

  function confirmActivityCost(id: number) {
    const costText = costEdits[id]?.trim()

    if (!costText) {
      setChatReplies((previous) => [
        ...previous,
        'Please enter an activity cost.',
      ])
      return
    }

    const cost = Number(costText)

    if (!Number.isFinite(cost) || cost < 0) {
      setChatReplies((previous) => [
        ...previous,
        'Please enter a valid cost of zero or more.',
      ])
      return
    }

    setActivities((previous) =>
      previous.map((activity) =>
        activity.id === id
          ? {
              ...activity,
              cost,
              costStatus: 'user_provided',
              costSource: 'user_entered',
              costConfidence: 'user_provided',
              costExplanation:
                'Cost entered and confirmed by the user.',
            }
          : activity
      )
    )

    setCostEdits((previous) => {
      const updated = { ...previous }
      delete updated[id]
      return updated
    })

    setSaved(false)

    setChatReplies((previous) => [
      ...previous,
      'Activity price confirmed successfully.',
    ])
  }

  // ------------------------------------------------
  // LOADING STATES
  // ------------------------------------------------

  const [isPlanning, setIsPlanning] = useState(false)
  const [isOptimizingBudget, setIsOptimizingBudget] =
    useState(false)

  const optimizingRef = useRef(false)
  const eventSearchControllerRef =
    useRef<AbortController | null>(null)

  // ------------------------------------------------
  // BUDGET CALCULATIONS
  // ------------------------------------------------

  const total = activities.reduce(
    (sum, activity) => sum + (activity.cost ?? 0),
    0
  )

  const hasUnknownCosts = activities.some(
    (activity) => activity.cost === null
  )

  const remaining = budget - total

  const progress =
    budget > 0
      ? Math.min((total / budget) * 100, 100)
      : 0


useEffect(() => {
  console.table(
    activities.map((activity) => ({
      id: activity.id,
      title: activity.title,
      cost: activity.cost,
      costStatus: activity.costStatus,
    }))
  )

  console.log('Has unknown costs:', hasUnknownCosts)
}, [activities, hasUnknownCosts])


  // ------------------------------------------------
  // LOAD SAVED TRIPS
  // ------------------------------------------------

  const loadSavedTrips = useCallback(async () => {
    setIsLoadingTrips(true)

    try {
      const response = await authenticatedFetch(
        SAVED_TRIPS_API_URL,
        {
          headers: getAuthHeaders(),
        }
      )

      if (!response.ok) {
        throw new Error('Could not load saved trips.')
      }

      const data = await readJson<SavedTrip[]>(response)

      if (!Array.isArray(data)) {
        throw new Error('Unexpected saved-trips response.')
      }

      setSavedTrips(data)
    } catch (error) {
      console.error('Loading saved trips failed:', error)
    } finally {
      setIsLoadingTrips(false)
    }
  }, [])

  useEffect(() => {
    void loadSavedTrips()
  }, [loadSavedTrips])

  // ------------------------------------------------
  // SEARCH PLACES
  // ------------------------------------------------

  async function searchPlaces(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault()

    if (isSearchingPlaces) return

    const query = placeQuery.trim()
    const city = destination.trim()

    if (!query) {
      setPlaceSearchError('Please enter a place to search.')
      return
    }

    if (!city) {
      setPlaceSearchError(
        'Please enter a destination city first.'
      )
      return
    }

    setIsSearchingPlaces(true)
    setPlaceSearchError('')
    setHasSearchedPlaces(true)
    setPlaces([])
    setFailedPlaceImages(new Set())
    setSelectedPlace(null)
    setSelectedNearbyPlace(null)

    try {
      const params = new URLSearchParams({
        q: query,
        city,
      })

      const response = await fetch(
        `${PLACE_SEARCH_API_URL}?${params.toString()}`
      )

      const data = await readJson<PlaceSearchResponse>(response)

      if (!response.ok) {
        throw new Error(data.error || 'Place search failed.')
      }

      if (!Array.isArray(data.results)) {
        throw new Error(
          'The place-search response has an unexpected format.'
        )
      }

      const normalizedPlaces = data.results
  .map(normalizePlaceCoordinates)
  .filter(
    (place): place is PlaceSearchResult => place !== null
  )

setPlaces(normalizedPlaces)

if (normalizedPlaces.length === 0) {
  setPlaceSearchError(
  'No places with valid location coordinates were found. Try another search.'
)
}

    } catch (error) {
      setPlaceSearchError(
        getErrorMessage(error, 'Unable to search for places.')
      )
    } finally {
      setIsSearchingPlaces(false)
    }
  }

  // ------------------------------------------------
  // LOAD NEARBY FOOD PLACES
  // ------------------------------------------------

  const loadFoodPlaces = useCallback(async () => {
    if (isLoadingFoodPlaces) return

    setIsLoadingFoodPlaces(true)
    setFoodPlacesError('')
    setHasLoadedFoodPlaces(false)
    setFoodPlaces([])

    try {
      let latitude: number
      let longitude: number

      if (selectedPlace) {
        latitude = Number(selectedPlace.latitude)
        longitude = Number(selectedPlace.longitude)
      } else {
        if (!navigator.geolocation) {
          throw new Error(
            'Your browser does not support location access. Search for a place first and select it to discover nearby food.'
          )
        }

        const position = await new Promise<GeolocationPosition>(
          (resolve, reject) => {
            navigator.geolocation.getCurrentPosition(
              resolve,
              reject,
              {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 60000,
              }
            )
          }
        )

        latitude = position.coords.latitude
        longitude = position.coords.longitude
      }

      if (
        !Number.isFinite(latitude) ||
        !Number.isFinite(longitude) ||
        latitude < -90 ||
        latitude > 90 ||
        longitude < -180 ||
        longitude > 180
      ) {
        throw new Error(
          'The selected location has invalid coordinates.'
        )
      }

      const params = new URLSearchParams({
        latitude: String(latitude),
        longitude: String(longitude),
      })

      const response = await fetch(
        `${FOOD_PLACES_API_URL}?${params.toString()}`
      )

      const data = await readJson<FoodPlacesResponse>(response)

      if (!response.ok) {
        throw new Error(
          data.message ||
            data.error ||
            'Unable to load nearby food places.'
        )
      }

      if (!Array.isArray(data.results)) {
        throw new Error(
          'The food places API returned an unexpected response.'
        )
      }

      setFoodPlaces(data.results)
      setHasLoadedFoodPlaces(true)
    } catch (error) {
      let message = getErrorMessage(
        error,
        'Unable to load nearby food places.'
      )

      if (isGeolocationError(error)) {
        if (error.code === error.PERMISSION_DENIED) {
          message =
            'Location permission was denied. Select a place in Explore Places first, then open Food & cafés to find food nearby.'
        } else if (error.code === error.TIMEOUT) {
          message =
            'Location request timed out. Please try again or select a place first.'
        } else if (error.code === error.POSITION_UNAVAILABLE) {
          message =
            'Your current location could not be determined. Please select a place first.'
        }
      }

      setFoodPlacesError(message)
    } finally {
      setIsLoadingFoodPlaces(false)
    }
  }, [selectedPlace, isLoadingFoodPlaces])

  // --------------------------------------------------
// LOAD EVENTS FROM PREDICTHQ
// --------------------------------------------------

  const loadEvents = async () => {
  eventSearchControllerRef.current?.abort()

  const controller = new AbortController()
  eventSearchControllerRef.current = controller

  setIsLoadingEvents(true)
  setEventError('')
  setHasSearchedEvents(true)

  try {
    let latitude: number
    let longitude: number

    const selectedLatitude = selectedPlace
      ? Number(selectedPlace.latitude)
      : NaN

    const selectedLongitude = selectedPlace
      ? Number(selectedPlace.longitude)
      : NaN

    if (
      selectedPlace &&
      Number.isFinite(selectedLatitude) &&
      Number.isFinite(selectedLongitude) &&
      selectedLatitude >= -90 &&
      selectedLatitude <= 90 &&
      selectedLongitude >= -180 &&
      selectedLongitude <= 180
    ) {
      latitude = selectedLatitude
      longitude = selectedLongitude
    } else {
      const position = await new Promise<GeolocationPosition>(
        (resolve, reject) => {
          if (!navigator.geolocation) {
            reject(
              new Error('Geolocation is not supported by this browser.')
            )
            return
          }

          navigator.geolocation.getCurrentPosition(
            resolve,
            () => {
              reject(
                new Error(
                  'Please allow location access to discover nearby events.'
                )
              )
            },
            {
              enableHighAccuracy: true,
              timeout: 10000,
              maximumAge: 60000,
            }
          )
        }
      )

      latitude = position.coords.latitude
      longitude = position.coords.longitude
    }

    if (controller.signal.aborted) return

    const results = await searchEvents(
      {
        latitude,
        longitude,
        radius: eventRadius,
        days: eventDays,
        category: eventCategory || undefined,
      },
      controller.signal
    )

    if (!controller.signal.aborted) {
      setEvents(results)
    }
  } catch (error) {
    if (controller.signal.aborted) return

    setEvents([])
    setEventError(
      getErrorMessage(error, 'Unable to load events right now.')
    )
  } finally {
    if (eventSearchControllerRef.current === controller) {
      eventSearchControllerRef.current = null
      setIsLoadingEvents(false)
    }
  }
}

  // ------------------------------------------------
  // FILTER FOOD PLACES
  // ------------------------------------------------

  const filteredFoodPlaces = foodPlaces.filter((place) => {
    const query = foodSearch.trim().toLowerCase()

    const matchesSearch =
      !query ||
      place.name.toLowerCase().includes(query) ||
      (place.cuisine || '').toLowerCase().includes(query) ||
      place.category.toLowerCase().includes(query)

    const category = place.category
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')

    const matchesCategory =
      foodCategory === 'All' ||
      (foodCategory === 'Restaurants' &&
        category.includes('restaurant')) ||
      (foodCategory === 'Cafés' &&
        category.includes('cafe')) ||
      (foodCategory === 'Fast food' &&
        (category.includes('fast_food') ||
          category.includes('fast food'))) ||
      (foodCategory === 'Bakeries' &&
        category.includes('bakery')) ||
      (foodCategory === 'Ice cream' &&
        (category.includes('ice_cream') ||
          category.includes('ice cream')))

    return matchesSearch && matchesCategory
  })

  // ------------------------------------------------
  // ADD FOOD PLACE TO ITINERARY
  // ------------------------------------------------

  function addFoodPlaceToItinerary(place: FoodPlace) {
    console.count('addFoodPlaceToItinerary called')

    const alreadyAdded = activities.some(
      (activity) =>
        activity.title.trim().toLowerCase() ===
        `food at ${place.name}`.toLowerCase()
    )

    if (alreadyAdded) {
      setChatReplies((previous) => [
        ...previous,
        `${place.name} is already in your itinerary.`,
      ])
      return
    }

    const activity: Activity = {
      id: Date.now(),
      time: 'Flexible',
      title: `Food at ${place.name}`,
      category: 'food',
      cost: null,
      duration: 'Flexible',
      costStatus: 'unknown',
      costSource: 'unavailable',
      costConfidence: 'none',
      costExplanation:
        'The food-place source does not provide a verified price. Check the menu or contact the venue before finalizing.',
    }

    setActivities((previous) => [...previous, activity])

    if (!tripRequest.trim()) {
      setTripRequest('Food outing with selected restaurants')
      setPrompt('Food outing with selected restaurants')
      setPlanDestination(destination)
    }

    setCostEdits({})
    setSaved(false)
    console.log(
  'Adding food notification for:',
  place.name
)

    setChatReplies((previous) => [
      ...previous,
      `${place.name} has been added to your itinerary. Its price is unavailable, so enter and confirm the cost before saving.`,
    ])

    scrollToSection('itinerary')
  }

  // ------------------------------------------------
  // GENERATE TRIP PLAN
  // ------------------------------------------------

  async function planTrip(
  request = prompt,
  movieDetails?: Pick<
    TMDBMovieDetails,
    'id' | 'title' | 'runtime' | 'release_date' | 'genres'
  >
) {
    const message = request.trim()
    const selectedDestination = destination.trim()

    if (!message) {
      setChatReplies((previous) => [
        ...previous,
        'Please describe the trip you want first.',
      ])
      return
    }

    if (!selectedDestination) {
      setChatReplies((previous) => [
        ...previous,
        'Please enter a destination first.',
      ])
      return
    }

    if (isPlanning || optimizingRef.current) return

    const requestedBudget = extractBudget(message) ?? budget

    if (
      !Number.isFinite(requestedBudget) ||
      requestedBudget <= 0
    ) {
      setChatReplies((previous) => [
        ...previous,
        'Please enter a valid budget.',
      ])
      return
    }

    setIsPlanning(true)

    setChatReplies((previous) => [
      ...previous,
      `Planning your outing in ${selectedDestination}: "${message}"`,
    ])

    try {
      const response = await authenticatedFetch(PLAN_API_URL, {
        method: 'POST',
        headers: getJsonAuthHeaders(),
        body: JSON.stringify({
  destination: selectedDestination,
  budget: requestedBudget,
  interests: ['food', 'sightseeing'],
  trip_request: message,

  ...(movieDetails
    ? {
        movie_details: {
          id: movieDetails.id,
          title: movieDetails.title,
          runtime: movieDetails.runtime,
          release_date: movieDetails.release_date,
          genres: movieDetails.genres,
        },
      }
    : {}),
}),
      })

      const data = await readJson<PlanResponse>(response)

      if (!response.ok) {
        throw new Error(data.error || 'Trip planning failed.')
      }

      if (!Array.isArray(data.activities)) {
        throw new Error(
          'The planning API returned invalid activities.'
        )
      }

      if (
        data.status !== 'success' &&
        data.status !== 'needs_confirmation'
      ) {
        throw new Error(
          data.message || 'The planner returned an unexpected status.'
        )
      }

      const invalidActivity = data.activities.find(
        (activity) =>
          !activity.name?.trim() ||
          !isValidCost(activity.estimated_cost)
      )

      if (invalidActivity) {
        throw new Error(
          `The estimated cost for "${invalidActivity.name || 'an activity'}" is invalid.`
        )
      }

      const optimizedActivities = convertApiActivities(
        data.activities
      )

      setActivities(optimizedActivities)
      setCostEdits({})

      setPlanDataType(
        data.data_type || 'AI-GENERATED — costs require verification'
      )
      setBudget(requestedBudget)
      setPrompt(message)
      setTripRequest(message)
      setDestination(selectedDestination)
      setPlanDestination(data.destination || selectedDestination)

      setNewActivity('')
      setNewTime('')
      setNewCost('')
      setShowAddActivity(false)
      setSaved(false)
      setActiveSavedTripId(null)

      const excludedMessage =
        data.excluded_activities?.length
          ? ` Excluded activities: ${data.excluded_activities
              .map((activity) => activity.name)
              .join(', ')}.`
          : ''

      const estimatedMessage =
        data.estimated_total !== null &&
        Number.isFinite(Number(data.estimated_total))
          ? ` Estimated total: ${formatCurrency(
              Number(data.estimated_total)
            )}.`
          : ' A complete estimated total is not available.'

      const unknownPriceMessage =
        optimizedActivities.some(
          (activity) => activity.cost === null
        )
          ? ' Some activity prices are still unavailable.'
          : ''

      if (
        data.status === 'needs_confirmation' ||
        data.requires_user_action
      ) {
        setChatReplies((previous) => [
          ...previous,
          data.planning_note ||
            'Some requested activities need price or budget confirmation.',
          'Your itinerary is displayed. Review activities with unavailable prices or budget requirements before finalizing your trip.',
          excludedMessage.trim(),
          data.data_type || '',
        ].filter(Boolean))

        scrollToSection('itinerary')
        return
      }

      setChatReplies((previous) => [
        ...previous,
        `${data.message || 'Your itinerary has been generated and optimized.'} ${
          data.planning_note || ''
        }${excludedMessage}${estimatedMessage}${unknownPriceMessage}`,
        data.data_type || '',
      ].filter(Boolean))

      scrollToSection('itinerary')
    } catch (error) {
      setChatReplies((previous) => [
        ...previous,
        getErrorMessage(
          error,
          'Unable to generate your trip plan. Please try again.'
        ),
      ])
    } finally {
      setIsPlanning(false)
    }
  }


  // --------------------------------------------------
  // SAVE OR UPDATE CURRENT TRIP
  // --------------------------------------------------

  async function saveCurrentTrip() {
    if (activities.length === 0) {
      setChatReplies((previous) => [
        ...previous,
        'Generate a plan or add an activity before saving.',
      ])
      return
    }

    if (hasUnknownCosts) {
      setChatReplies((previous) => [
        ...previous,
        'Some activity prices are unavailable. Please confirm or add those costs before saving this trip.',
      ])
      return
    }

    if (isSaving) return

    setIsSaving(true)

    try {
      const tripData = {
        title: `${planDestination || destination} Trip`.slice(0, 200),
        destination: planDestination || destination,
        user_request: tripRequest,
        budget,
        estimated_total: total,

        activities: activities.map((activity) => ({
          name: activity.title,
          time: activity.time,
          estimated_cost: activity.cost,
          type: activity.category,

          cost_status:
            activity.costStatus === 'user_confirmed'
              ? 'user_provided'
              : activity.costStatus ||
                (activity.cost === null ? 'unknown' : 'estimated'),

          cost_source: activity.costSource || 'unknown',
          cost_confidence: activity.costConfidence || 'unknown',
          cost_explanation: activity.costExplanation || '',

          priority: activity.priority || 'optional',
          requested: activity.requested ?? false,
          reason: activity.reason || '',
        })),
      }

      const isUpdating = activeSavedTripId !== null

      const url = isUpdating
        ? `${SAVED_TRIPS_API_URL}${activeSavedTripId}/`
        : SAVED_TRIPS_API_URL

      const response = await authenticatedFetch(url, {
        method: isUpdating ? 'PATCH' : 'POST',
        headers: getJsonAuthHeaders(),
        body: JSON.stringify(tripData),
      })

      const data = await readJson<{
        id: number
        error?: string
        detail?: string
      }>(response)

      if (!response.ok) {
        throw new Error(
          data.detail ||
            data.error ||
            'Unable to save this trip.'
        )
      }

      setActiveSavedTripId(data.id)
      setSaved(true)

      setChatReplies((previous) => [
        ...previous,
        isUpdating
          ? 'Your existing trip has been updated successfully! ❤️'
          : 'Your trip has been saved successfully! ❤️',
      ])

      await loadSavedTrips()
    } catch (error) {
      setChatReplies((previous) => [
        ...previous,
        getErrorMessage(error, 'Something went wrong while saving.'),
      ])
    } finally {
      setIsSaving(false)
    }
  }

  // --------------------------------------------------
  // OPTIMIZE CURRENT BUDGET
  // --------------------------------------------------

  async function optimizeCurrentBudget() {
    if (activities.length === 0) {
      setChatReplies((previous) => [
        ...previous,
        'Please generate a trip plan or add activities before optimizing your budget.',
      ])
      return
    }

    if (optimizingRef.current || isPlanning) return

    if (!Number.isFinite(budget) || budget <= 0) {
      setChatReplies((previous) => [
        ...previous,
        'Please enter a valid budget before optimizing.',
      ])
      return
    }

    optimizingRef.current = true
    setIsOptimizingBudget(true)

    try {
      const response = await authenticatedFetch(
        BUDGET_PLAN_API_URL,
        {
          method: 'POST',
          headers: getJsonAuthHeaders(),
          body: JSON.stringify({
            user_message:
              tripRequest ||
              'Optimize my current travel itinerary.',
            budget,

            activities: activities.map((activity) => ({
              name: activity.title,
              estimated_cost: activity.cost,
              time: activity.time,
              type: activity.category,

              cost_status:
                activity.costStatus === 'user_confirmed'
                  ? 'user_provided'
                  : activity.costStatus === 'verified' ||
                      activity.costStatus === 'estimated' ||
                      activity.costStatus === 'unknown' ||
                      activity.costStatus === 'user_provided'
                    ? activity.costStatus
                    : activity.cost === null
                      ? 'unknown'
                      : 'estimated',

              priority:
                activity.priority ??
                (activity.requested ? 'preferred' : 'optional'),

              requested: activity.requested ?? false,

              reason: activity.reason || '',

              optional: activity.priority
                ? activity.priority === 'optional'
                : !activity.requested,
            })),
          }),
        }
      )

      const data =
        await readJson<BudgetPlanResponse>(response)

      if (!response.ok) {
        throw new Error(
          data.error || 'Budget optimization failed.'
        )
      }

      if (data.status === 'needs_confirmation') {
        const planningNote =
          data.planning_note ||
          'Your essential activities need more budget. Please review your itinerary.'

        setChatReplies((previous) =>
          previous.includes(planningNote)
            ? previous
            : [...previous, planningNote]
        )

        return
      }

      if (!Array.isArray(data.activities)) {
        throw new Error(
          'The budget API returned invalid activities.'
        )
      }

      const invalidActivity = data.activities.find(
        (activity) =>
          !activity.name ||
          !isValidCost(activity.estimated_cost)
      )

      if (invalidActivity) {
        throw new Error(
          `The estimated cost for "${invalidActivity.name}" is invalid. Your existing itinerary has been preserved.`
        )
      }

      const optimizedActivities = convertBudgetActivities(
        data.activities
      )

      setActivities(optimizedActivities)
      setCostEdits({})
      setSaved(false)

      const excludedMessage =
        data.excluded_activities?.length > 0
          ? ` Excluded activities: ${data.excluded_activities
              .map((activity) => activity.name)
              .join(', ')}.`
          : ''

      const totalMessage =
        data.estimated_total !== null &&
        Number.isFinite(Number(data.estimated_total))
          ? `Known or estimated total: ${formatCurrency(
              Number(data.estimated_total)
            )}.`
          : 'The estimated total is unavailable.'

      const unknownMessage =
        optimizedActivities.some(
          (activity) => activity.cost === null
        )
          ? ' Some activity prices are still unavailable.'
          : ''

      setChatReplies((previous) => [
        ...previous,
        `Budget optimization completed! ${
          data.planning_note || ''
        }${excludedMessage}${unknownMessage}`,
        totalMessage,
      ])
    } catch (error) {
      setChatReplies((previous) => [
        ...previous,
        getErrorMessage(
          error,
          'Unable to optimize your budget.'
        ),
      ])
    } finally {
      optimizingRef.current = false
      setIsOptimizingBudget(false)
    }
  }


  // --------------------------------------------------
  // OPEN SAVED TRIP
  // --------------------------------------------------

  function openSavedTrip(trip: SavedTrip) {
    if (
      !Array.isArray(trip.activities) ||
      !Number.isFinite(Number(trip.budget)) ||
      Number(trip.budget) <= 0
    ) {
      setChatReplies((previous) => [
        ...previous,
        'This saved trip contains invalid data and cannot be opened.',
      ])
      return
    }

    const invalidActivity = trip.activities.find(
      (activity) =>
        !activity.name ||
        !isValidCost(activity.estimated_cost)
    )

    if (invalidActivity) {
      setChatReplies((previous) => [
        ...previous,
        `The cost for "${invalidActivity.name}" is invalid. This saved trip cannot be opened.`,
      ])
      return
    }

    const openedActivities: Activity[] =
  trip.activities.map((activity, index) => ({
    id: Date.now() + index,
    title: activity.name,
    time: activity.time || 'Flexible',
    category: activity.type || 'Activity',
    cost: activity.estimated_cost,
    duration: 'Flexible',

    costStatus:
      activity.cost_status ||
      (activity.estimated_cost === null
        ? 'unknown'
        : 'estimated'),

    costSource:
      activity.cost_source ||
      (activity.estimated_cost === null
        ? 'unavailable'
        : 'unknown'),

    costConfidence:
      activity.cost_confidence || 'unknown',

    costExplanation:
      activity.cost_explanation ||
      'This saved activity cost has not been independently verified.',

    priority: activity.priority,
    requested: activity.requested,
    reason: activity.reason,
  }))

    setActivities(openedActivities)
    setCostEdits({})

    setPlanDataType(
      'SAVED ITINERARY — costs are not live-verified'
    )
    setBudget(Number(trip.budget))
    setDestination(trip.destination)
    setPlanDestination(trip.destination)
    setTripRequest(trip.user_request || trip.title)
    setPrompt(trip.user_request || '')
    setActiveSavedTripId(trip.id)
    setSaved(
      !openedActivities.some(
        (activity) => activity.cost === null
      )
    )
    setShowAddActivity(false)

    setChatReplies((previous) => [
      ...previous,
      `"${trip.title}" has been opened successfully.`,
    ])

    scrollToSection('itinerary')
  }

  // --------------------------------------------------
  // DELETE SAVED TRIP
  // --------------------------------------------------

  async function deleteSavedTrip(id: number) {
    if (!window.confirm('Are you sure you want to delete this saved trip?')) {
      return
    }

    try {
      const response = await authenticatedFetch(
        `${SAVED_TRIPS_API_URL}${id}/`,
        {
          method: 'DELETE',
          headers: getAuthHeaders(),
        }
      )

      if (!response.ok) {
        const data = await readJson<{
          error?: string
          detail?: string
        }>(response)

        throw new Error(
          data.detail || data.error || 'Unable to delete this trip.'
        )
      }

      setSavedTrips((previous) =>
        previous.filter((trip) => trip.id !== id)
      )

      if (activeSavedTripId === id) {
        setActiveSavedTripId(null)
        setSaved(false)
      }

      setChatReplies((previous) => [
        ...previous,
        'Your saved trip has been deleted successfully.',
      ])
    } catch (error) {
      setChatReplies((previous) => [
        ...previous,
        getErrorMessage(error, 'Unable to delete this trip.'),
      ])
    }
  }

  // --------------------------------------------------
  // REMOVE ACTIVITY
  // --------------------------------------------------

  function removeActivity(id: number) {
    setActivities((previous) =>
      previous.filter((activity) => activity.id !== id)
    )

    setCostEdits((previous) => {
      const updated = { ...previous }
      delete updated[id]
      return updated
    })

    setSaved(false)
  }

  function startEditingActivity(activity: Activity) {
  setEditingActivityId(activity.id)
  setEditActivityTitle(activity.title)
  setEditActivityTime(activity.time)
  setEditActivityCategory(activity.category)
  setEditActivityDuration(activity.duration)
}

function cancelEditingActivity() {
  setEditingActivityId(null)
  setEditActivityTitle('')
  setEditActivityTime('')
  setEditActivityCategory('')
  setEditActivityDuration('')
}

function saveEditedActivity() {
  const title = editActivityTitle.trim()
  const time = editActivityTime.trim()
  const category = editActivityCategory.trim()
  const duration = editActivityDuration.trim()

  if (!title || !time || !category || !duration) {
    setChatReplies((previous) => [
      ...previous,
      'Please fill in all activity details before saving.',
    ])
    return
  }

  setActivities((previous) =>
    previous.map((activity) =>
      activity.id === editingActivityId
        ? {
            ...activity,
            title,
            time,
            category,
            duration,
          }
        : activity
    )
  )

  cancelEditingActivity()
  setSaved(false)
}

function moveActivity(id: number, direction: -1 | 1) {
  setActivities((previous) => {
    const currentIndex = previous.findIndex(
      (activity) => activity.id === id
    )

    const targetIndex = currentIndex + direction

    if (
      currentIndex === -1 ||
      targetIndex < 0 ||
      targetIndex >= previous.length
    ) {
      return previous
    }

    const updated = [...previous]

    ;[updated[currentIndex], updated[targetIndex]] = [
      updated[targetIndex],
      updated[currentIndex],
    ]

    return updated
  })

  setSaved(false)
}

  // --------------------------------------------------
  // ADD CUSTOM ACTIVITY
  // --------------------------------------------------

function addActivity() {
  const title = newActivity.trim()
  const time = newTime.trim()
  const costText = newCost.trim()

  if (!title) {
    setChatReplies((previous) => [
      ...previous,
      'Please enter an activity name.',
    ])
    return
  }

  if (!time) {
    setChatReplies((previous) => [
      ...previous,
      'Please enter an activity time.',
    ])
    return
  }

  let cost: number | null = null

  if (costText !== '') {
    const parsedCost = Number(costText)

    if (!Number.isFinite(parsedCost) || parsedCost < 0) {
      setChatReplies((previous) => [
        ...previous,
        'Please enter a valid cost of zero or more, or leave it blank if unknown.',
      ])
      return
    }

    cost = parsedCost
  }

  const activity: Activity = {
    id: Date.now(),
    time,
    title,
    category: 'Custom',
    cost,
    duration: 'Flexible',
    ...(cost === null
      ? {
          costStatus: 'unknown',
          costSource: 'unavailable',
          costConfidence: 'unknown',
          costExplanation: 'Price has not been confirmed.',
        }
      : {}),
  }

  setActivities((previous) => [...previous, activity])
  setNewActivity('')
  setNewTime('')
  setNewCost('')
  setShowAddActivity(false)
  setSaved(false)
}

  // --------------------------------------------------
  // ADD NEARBY PLACE TO ITINERARY
  // --------------------------------------------------

  function addNearbyPlaceToItinerary(place: NearbyPlace) {
    const alreadyAdded = activities.some(
      (activity) =>
        activity.title.trim().toLowerCase() ===
        place.name.trim().toLowerCase()
    )

    if (alreadyAdded) {
      setChatReplies((previous) => [
        ...previous,
        `${place.name} is already in your itinerary.`,
      ])
      return
    }

    const activity: Activity = {
      id: Date.now(),
      time: 'Flexible',
      title: place.name,
      category: 'sightseeing',
      cost: null,
      duration: 'Flexible',
      costStatus: 'unknown',
      costSource: 'unavailable',
      costConfidence: 'none',
      costExplanation:
        'A reliable current entry or visit cost is not available. Confirm before finalizing.',
    }

    setActivities((previous) => [...previous, activity])

    if (!tripRequest.trim()) {
      setTripRequest('Itinerary with selected places')
      setPrompt('Itinerary with selected places')
      setPlanDestination(destination)
    }

    setCostEdits({})
    setSaved(false)

    setChatReplies((previous) => [
      ...previous,
      `${place.name} has been added to your itinerary. Its price is currently unavailable, so please confirm it before saving.`,
    ])

    scrollToSection('itinerary')
  }

// --------------------------------------------------
// SEARCH MOVIES USING OMDb API
// --------------------------------------------------

async function searchMovies(page = 1) {
  const query = movieSearch.trim()

  if (query.length < 2) {
    setMovieError('Please enter at least 2 characters to search.')
    setMovies([])
    setHasSearchedMovies(false)
    return
  }

  setIsLoadingMovies(true)
  setMovieError('')
  setHasSearchedMovies(true)

  try {
    const response = await fetch(
  `${MOVIES_SEARCH_API_URL}?query=${encodeURIComponent(query)}&page=${page}`
)

    const data = await response.json()

    if (!response.ok || data.status !== 'success') {
      throw new Error(
        data.message || 'Unable to search movies. Please try again.'
      )
    }

    setMovies(data.movies || [])
    setMoviePage(data.page || page)
    setMovieTotalResults(data.total_results || 0)
  } catch (error) {
    console.error('Movie search failed:', error)

    setMovies([])
    setMovieError(
      error instanceof Error
        ? error.message
        : 'Something went wrong while searching movies.'
    )
  } finally {
    setIsLoadingMovies(false)
  }
}


// --------------------------------------------------
// DISCOVER MOVIES USING TMDB
// --------------------------------------------------

async function loadTMDBMovies(
  category: 'now_playing' | 'upcoming' | 'popular' = tmdbCategory,
  page = 1
) {
  setIsLoadingTMDB(true)
  setTmdbError('')

  try {
    const response = await fetch(
      `${TMDB_DISCOVER_API_URL}?category=${category}&page=${page}`
    )

    const data = await response.json()

    if (!response.ok) {
      throw new Error(
        data.error || 'Unable to discover movies. Please try again.'
      )
    }

    setTmdbMovies(data.results || [])
    setTmdbCategory(category)
    setTmdbPage(data.page || page)
    setTmdbTotalPages(data.total_pages || 1)
    setTmdbTotalResults(data.total_results || 0)

    // Clear previously selected movie details
    setSelectedTMDBMovie(null)
    setMovieDetailsError('')
  } catch (error) {
    console.error('TMDB discovery failed:', error)

    setTmdbMovies([])
    setTmdbError(
      error instanceof Error
        ? error.message
        : 'Something went wrong while discovering movies.'
    )
  } finally {
    setIsLoadingTMDB(false)
  }
}

// --------------------------------------------------
// SEARCH MOVIES USING TMDB
// --------------------------------------------------

async function searchTMDBMovies(query: string, page = 1) {
  const searchQuery = query.trim()

  if (searchQuery.length < 2) {
    setTmdbError('Please enter at least 2 characters to search.')
    setTmdbMovies([])
    return
  }

  setIsLoadingTMDB(true)
  setTmdbError('')
  setMovieDetailsError('')
  setSelectedTMDBMovie(null)

  try {
    const response = await fetch(
      `${TMDB_SEARCH_API_URL}?query=${encodeURIComponent(searchQuery)}&page=${page}`
    )

    const data = await response.json()

    if (!response.ok) {
      throw new Error(
        data.error || 'Unable to search movies. Please try again.'
      )
    }

    setTmdbMovies(data.results || [])
    setTmdbPage(data.page || page)
    setTmdbTotalPages(data.total_pages || 1)
    setTmdbTotalResults(data.total_results || 0)
  } catch (error) {
    console.error('TMDB movie search failed:', error)

    setTmdbMovies([])
    setTmdbError(
      error instanceof Error
        ? error.message
        : 'Something went wrong while searching movies.'
    )
  } finally {
    setIsLoadingTMDB(false)
  }
}


 // --------------------------------------------------
 // LOAD INDIVIDUAL MOVIE DETAILS
 // --------------------------------------------------

async function loadTMDBMovieDetails(movieId: number) {
  setIsLoadingMovieDetails(true)
  setMovieDetailsError('')
  setSelectedTMDBMovie(null)

  try {
    const response = await fetch(
      `${TMDB_MOVIE_DETAILS_API_URL}${movieId}/`
    )

    const data = await response.json()

    if (!response.ok) {
      throw new Error(
        data.error || 'Unable to load movie details.'
      )
    }

    setSelectedTMDBMovie(data)
  } catch (error) {
    console.error('Movie details failed:', error)

    setMovieDetailsError(
      error instanceof Error
        ? error.message
        : 'Something went wrong while loading movie details.'
    )
  } finally {
    setIsLoadingMovieDetails(false)
  }
}


// --------------------------------------------------
// MOVIES OUTING → TRIP COMPANION
// --------------------------------------------------


function planMovieOuting() {
  const movie = movieSearch.trim()

  let outingInstruction = ''

  switch (movieOutingType) {
    case 'Movie only':
  outingInstruction =
    'The cinema experience is the sole required activity for this outing.'
  break

    case 'Movie + Dinner':
      outingInstruction =
        'Include both a cinema activity and a separate dinner activity after the movie.'
      break

    case 'Movie + Food':
      outingInstruction =
        'Include both a cinema activity and a separate local food experience.'
      break

    case 'Movie + Café':
      outingInstruction =
        'Include both a cinema activity and a separate cafe or coffee experience.'
      break

    default:
      outingInstruction =
        'Include the cinema experience as the primary required activity.'
  }

  const request = [
    'Help me plan a cinema outing in ' + destination + '.',

    movie
      ? 'Movie I am interested in: ' + movie + '.'
      : 'Suggest suitable movie options, with current releases requiring verification.',

    'Preferred genre: ' + movieGenre + '.',

    'Outing preference: ' + movieOutingType + '.',

    'The cinema experience must be included as a required itinerary activity.',

    outingInstruction,

    'Prioritize the requested cinema experience in the itinerary.',

    'Keep movie showtimes, theatre availability and ticket prices clearly marked as unverified unless live data is available.',

    'Do not invent movie ticket prices, theatre availability or showtimes.',

    'Clearly distinguish estimated costs from verified prices. If a reliable cost is unavailable, keep estimated_cost as null and mark the cost status as unknown.',
  ].join(' ')

    const matchingMovie =
    selectedTMDBMovie &&
    selectedTMDBMovie.title.trim().toLowerCase() ===
      movie.toLowerCase()
      ? {
          id: selectedTMDBMovie.id,
          title: selectedTMDBMovie.title,
          runtime: selectedTMDBMovie.runtime,
          release_date: selectedTMDBMovie.release_date,
          genres: selectedTMDBMovie.genres,
        }
      : undefined

  void planTrip(request, matchingMovie)

  document.getElementById('companion')?.scrollIntoView({
    behavior: 'smooth',
    block: 'start',
  })
}


  // --------------------------------------------------
  // TRIP COMPANION CHAT
  // --------------------------------------------------

  async function sendChat(messageOverride?: string) {
  const message = (messageOverride ?? chatMessage).trim()

    if (!message || isChatLoading) return

    const lowerMessage = message.toLowerCase()

    setChatReplies((previous) => [
      ...previous,
      `You: ${message}`,
    ])

    setChatMessage('')

    const budgetMatch = message.match(
      /₹\s*([\d,]+)|\b([\d,]+)\s*rupees?\b/i
    )

    // UPDATE BUDGET THROUGH CHAT

    if (lowerMessage.includes('budget') && budgetMatch) {
      const amount = Number(
        (budgetMatch[1] || budgetMatch[2]).replace(/,/g, '')
      )

      if (Number.isFinite(amount) && amount > 0) {
        setBudget(amount)
        setSaved(false)

        setChatReplies((previous) => [
          ...previous,
          `Your budget has been updated to ${formatCurrency(amount)}.`,
        ])
      } else {
        setChatReplies((previous) => [
          ...previous,
          'Please enter a valid budget amount.',
        ])
      }

      return
    }



    // ADD ACTIVITY THROUGH CHAT

    if (/\badd\b/i.test(lowerMessage)) {
      const cost = budgetMatch
        ? Number(
            (budgetMatch[1] || budgetMatch[2]).replace(/,/g, '')
          )
        : null

      if (cost !== null && (!Number.isFinite(cost) || cost < 0)) {
        setChatReplies((previous) => [
          ...previous,
          'Please enter a valid activity cost.',
        ])
        return
      }

      const title = message
        .replace(/^.*?\badd\b/i, '')
        .replace(/₹\s*[\d,]+|\b[\d,]+\s*rupees?\b/i, '')
        .replace(/\bto\s+my\b.*$/i, '')
        .replace(/\bfor\b\s*$/i, '')
        .replace(/[.!?,]/g, '')
        .trim()

      if (!title) {
        setChatReplies((previous) => [
          ...previous,
          'Please mention the activity name.',
        ])
        return
      }

      const activity: Activity = {
        id: Date.now(),
        time: 'Flexible',
        title: title.charAt(0).toUpperCase() + title.slice(1),
        category: 'Custom',
        cost,
        duration: 'Flexible',
        ...(cost === null
          ? {
              costStatus: 'unknown',
              costSource: 'unavailable',
              costConfidence: 'unknown',
              costExplanation: 'Price has not been confirmed.',
            }
          : {
              costStatus: 'user_provided',
              costSource: 'user_entered',
              costConfidence: 'user_provided',
              costExplanation: 'Cost entered by the user through Trip Companion.',
            }),
      }

      setActivities((previous) => [...previous, activity])
      setPlanDestination(destination)
      setSaved(false)

      setChatReplies((previous) => [
        ...previous,
        cost === null
          ? `${activity.title} added to your itinerary. Its price is unknown; please confirm it before saving.`
          : `${activity.title} added with your entered cost of ${formatCurrency(cost)}. This is user-provided, not an independently verified market price.`,
      ])

      return
    }



    // REMOVE ACTIVITY THROUGH CHAT

    if (/\bremove\b/i.test(lowerMessage)) {
      const removeTarget = lowerMessage
        .replace(/^.*?\bremove\b/i, '')
        .replace(/[.!?]/g, '')
        .replace(
          /\b(the|a|an|my|activity|please|from|itinerary)\b/g,
          ''
        )
        .trim()

      const normalise = (value: string) =>
        value
          .toLowerCase()
          .replace(/[^a-z0-9\s]/g, ' ')
          .split(/\s+/)
          .filter(Boolean)

      const targetWords = normalise(removeTarget)

      const activityToRemove = activities.find((activity) => {
        const titleWords = normalise(activity.title)

        return (
          targetWords.length > 0 &&
          targetWords.every((word) => titleWords.includes(word))
        )
      })

      if (activityToRemove) {
        removeActivity(activityToRemove.id)

        setChatReplies((previous) => [
          ...previous,
          `${activityToRemove.title} has been removed from your itinerary.`,
        ])
      } else {
        setChatReplies((previous) => [
          ...previous,
          activities.length === 0
            ? 'Your itinerary is empty. Generate a plan or add an activity first.'
            : `I couldn't match "${removeTarget}" with your activities. Current activities: ${activities
                .map((activity) => activity.title)
                .join(', ')}.`,
        ])
      }

      return
    }

    // SEND OTHER QUESTIONS TO RAG + GEMINI

    setIsChatLoading(true)

    try {
      const activitiesSummary =
        activities.length > 0
          ? activities
              .map(
                (activity) =>
                  `${activity.title} (${
                    activity.cost === null
                      ? 'price unavailable'
                      : formatCurrency(activity.cost)
                  })`
              )
              .join(', ')
          : 'No activities planned yet.'

      const companionMessage = `
Current destination: ${destination}

Current budget: ${formatCurrency(budget)}

Planned activities: ${activitiesSummary}

User question: ${message}
      `.trim()

      const response = await authenticatedFetch(
        TRIP_COMPANION_API_URL,
        {
          method: 'POST',
          headers: getJsonAuthHeaders(),
          body: JSON.stringify({
            message: companionMessage,
          }),
        }
      )

      const data =
        await readJson<TripCompanionResponse>(response)

      if (!response.ok) {
        if (response.status === 503) {
          throw new Error(
            'Our AI travel assistant is temporarily unavailable. Please try again shortly.'
          )
        }

        if (response.status === 500) {
          throw new Error(
            'Something went wrong while processing your message. Please try again.'
          )
        }

        throw new Error(
          data.error ||
            'Trip Companion could not process your request.'
        )
      }

      const reply = data.reply?.trim()

      if (!reply) {
        throw new Error(
          'Trip Companion returned an empty response.'
        )
      }

      let formattedReply = reply

      if (data.mode === 'FALLBACK') {
        formattedReply +=
          '\n\nℹ️ Source: Knowledge Base Fallback'
      } else if (data.mode === 'RAG') {
        formattedReply += '\n\n✨ Source: RAG + Gemini AI'

        if (data.sources?.length) {
          formattedReply +=
            `\nReferences: ${data.sources.join(', ')}`
        }

        formattedReply +=
          `\nRetrieved knowledge chunks: ${data.retrieved_chunks ?? 0}`
      }

      setChatReplies((previous) => [
        ...previous,
        formattedReply,
      ])
    } catch (error) {
      setChatReplies((previous) => [
        ...previous,
        getErrorMessage(
          error,
          'Unable to contact Trip Companion. Please try again.'
        ),
      ])
    } finally {
      setIsChatLoading(false)
    }
  }

  // --------------------------------------------------
  // DASHBOARD UI
  // --------------------------------------------------

  return (
    <div className="app-shell">

{/* SIDEBAR */}

<aside className="sidebar">
  <a className="brand" href="#home" onClick={() => setActiveSection('home')}>
    <span className="brand-icon">✳</span>
    <span>
      TripCraft <b>AI</b>
    </span>
  </a>

  <p className="nav-label">YOUR WORKSPACE</p>

  <nav className="navigation" aria-label="Main navigation">
    <a
      className={`nav-item ${activeSection === 'home' ? 'active' : ''}`}
      href="#home"
      onClick={() => setActiveSection('home')}
      aria-current={activeSection === 'home' ? 'page' : undefined}
    >
      <span className="nav-icon">⌂</span>
      <span>Discover</span>
    </a>

    <a
      className={`nav-item ${activeSection === 'events' ? 'active' : ''}`}
      href="#events"
      onClick={() => setActiveSection('events')}
      aria-current={activeSection === 'events' ? 'page' : undefined}
    >
      <span className="nav-icon">✳</span>
      <span>Explore</span>
    </a>

    <a
      className={`nav-item ${activeSection === 'itinerary' ? 'active' : ''}`}
      href="#itinerary"
      onClick={() => setActiveSection('itinerary')}
      aria-current={activeSection === 'itinerary' ? 'page' : undefined}
    >
      <span className="nav-icon">▤</span>
      <span>My itinerary</span>
    </a>

    <a
      className={`nav-item ${activeSection === 'saved-trips' ? 'active' : ''}`}
      href="#saved-trips"
      onClick={() => setActiveSection('saved-trips')}
      aria-current={activeSection === 'saved-trips' ? 'page' : undefined}
    >
      <span className="nav-icon">♡</span>
      <span>Saved trips</span>
    </a>

    <a
      className={`nav-item ${activeSection === 'budget' ? 'active' : ''}`}
      href="#budget"
      onClick={() => setActiveSection('budget')}
      aria-current={activeSection === 'budget' ? 'page' : undefined}
    >
      <span className="nav-icon">₹</span>
      <span>Budget planner</span>
    </a>

    <a
      className={`nav-item ${activeSection === 'companion' ? 'active' : ''}`}
      href="#companion"
      onClick={() => setActiveSection('companion')}
      aria-current={activeSection === 'companion' ? 'page' : undefined}
    >
      <span className="nav-icon">✧</span>
      <span>Trip companion</span>
    </a>
  </nav>

  <div className="sidebar-bottom">
    <div className="city-mini">
      <span className="city-mini-icon">📍</span>
      <span>
        <b>{destination.trim() || 'Choose destination'}</b>
        <small>Your selected destination</small>
      </span>
    </div>

    <div className="profile-mini">
      <div className="avatar">
        {user.username.charAt(0).toUpperCase()}
      </div>

      <span>
        <b>{user.username}</b>
        <small>Travel explorer</small>
      </span>

      <button type="button" onClick={onLogout}>
        Logout
      </button>
    </div>
  </div>
</aside>


      {/* MAIN CONTENT */}

      <main className="main-content" id="home">
        {/* TOPBAR */}

        <header className="topbar">
          <div className="breadcrumb">
            Workspace <span>/</span> <b>Discover</b>
          </div>

          <div className="top-actions">
            <span className="location-pill">
              ⌖ {destination.trim() || 'Choose destination'}
            </span>

            <div className="avatar small">
              {user.username.charAt(0).toUpperCase()}
            </div>
          </div>
        </header>

        {/* WELCOME SECTION */}

        <section className="welcome">
          <div className="welcome-content">
            <p className="eyebrow">
              <span className="eyebrow-dot" />
              YOUR NEXT STORY STARTS HERE
            </p>

            <h1>
              Make room for
              <br />
              <span>adventure.</span>
            </h1>

            <p className="welcome-copy">
              Discover your city, shape your budget, and build a
              day worth remembering. Your next memorable
              experience starts with TripCraft AI.
            </p>


<div className="welcome-tags">
  <a href="#events" onClick={() => setActiveSection('events')}>
    <span>✦</span> Discover places
  </a>

  <a href="#saved-trips" onClick={() => setActiveSection('saved-trips')}>
    <span>♡</span> Save experiences
  </a>

  <a href="#budget" onClick={() => setActiveSection('budget')}>
    <span>₹</span> Plan your budget
  </a>
</div>

          </div>

          <div className="welcome-art" aria-hidden="true">
            <span className="sun" />
            <span className="art-ring ring-one" />
            <span className="art-ring ring-two" />
            <span className="art-star">✦</span>

            <span className="art-label">
              GO SOMEWHERE
              <br />
              WONDERFUL
            </span>

            <span className="art-floating-card">
              <span className="floating-icon">✧</span>
              <span>
                <strong>Something wonderful</strong>
                <small>is waiting for you</small>
              </span>
            </span>
          </div>
        </section>

        {/* AI SEARCH AND TRIP PLANNER */}

        <section className="ai-search">
          <div className="ai-heading">
            <span className="sparkle">✳</span>

            <div>
              <b>Where should we go?</b>
              <small>
                Choose your destination and describe your outing.
              </small>
            </div>

            <span className="online-dot" />

            <small className="online-text">
              {isPlanning ? 'Planning...' : 'AI-assisted planner'}
            </small>
          </div>

          <div className="destination-input">
            <label htmlFor="destination">
              Where are you planning to explore?
            </label>

            <input
              id="destination"
              type="text"
              value={destination}
              onChange={(event) => {
                setDestination(event.target.value)
                setPlaces([])
                setSelectedPlace(null)
                setSelectedNearbyPlace(null)
                setFailedPlaceImages(new Set())
                setHasSearchedPlaces(false)
                setPlaceSearchError('')
              }}
              placeholder="Enter a city, e.g. Hyderabad"
            />
          </div>

          <form
            className="prompt-form"
            onSubmit={(event) => {
              event.preventDefault()
              void planTrip()
            }}
          >
            <span className="prompt-icon">✧</span>

            <input
              name="prompt"
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
              placeholder="e.g. Plan a fun evening under ₹2,000..."
              aria-label="Describe your trip"
              autoComplete="off"
            />

            <button
              type="submit"
              className="plan-button"
              disabled={isPlanning || isOptimizingBudget}
            >
              {isPlanning ? 'Planning...' : '✨ Build my plan →'}
            </button>
          </form>

          <div className="quick-prompts">
            <span>Try:</span>

            {suggestions.map((item) => (
              <button
                key={item.label}
                type="button"
                onClick={() => setPrompt(item.prompt)}
              >
                {item.label}
              </button>
            ))}
          </div>
        </section>

        {/* EXPLORE SECTION */}

        <section className="section-block" id="events">
          {/* SECTION HEADING */}

          <div className="section-heading">
            <div>
              <p className="eyebrow">MADE FOR YOUR MOOD</p>
              <h2>Explore your kind of day</h2>
            </div>
          </div>

          {/* CATEGORY CARDS */}

          <div className="category-grid">
            {[
              {
                emoji: '🎊',
                title: 'Events & festivals',
                detail: 'Dandiya, concerts and more',
                prompt: 'Find an event for my outing',
              },
              {
                emoji: '🌿',
                title: 'Places & escapes',
                detail: 'Explore new surroundings',
                prompt: 'Plan a day exploring places',
              },
              {
                emoji: '🍿',
                title: 'Movies & more',
                detail: 'Build a cinema outing',
                prompt: 'Plan a movie outing',
              },
              {
                emoji: '🍜',
                title: 'Food & cafés',
                detail: 'Follow your cravings',
                prompt: 'Plan a food trail',
              },
            ].map((item) => (
              <button
                className="category-card"
                key={item.title}
                type="button"
onClick={() => {
  setPrompt(item.prompt)

  if (item.title === 'Food & cafés') {
    setIsFoodSectionOpen(true)
    setFoodSearch('')
    setFoodCategory('All')
    void loadFoodPlaces()

  } else if (item.title === 'Places & escapes') {
    scrollToSection('place-search')

  } else if (item.title === 'Events & festivals') {
    setIsFoodSectionOpen(false)
    setIsMoviesSectionOpen(false)
    setIsEventsSectionOpen(true)

  } else if (item.title === 'Movies & more') {
    setIsFoodSectionOpen(false)
    setIsEventsSectionOpen(false)
    setIsMoviesSectionOpen(true)
  }
}}
              >
                <span className="category-emoji">
                  {item.emoji}
                </span>

                <span className="category-name">
                  {item.title}
                </span>

                <small>{item.detail}</small>

                <span className="card-arrow">↗</span>
              </button>
            ))}
          </div>

          {/* PLACE SEARCH */}

          <form
  className="prompt-form"
  id="place-search"
  onSubmit={searchPlaces}
>
            <span className="prompt-icon">⌕</span>

            <input
              type="text"
              value={placeQuery}
              onChange={(event) => setPlaceQuery(event.target.value)}
              placeholder="Search places, e.g. Charminar..."
              aria-label="Search places"
              autoComplete="off"
            />

            <button
              type="submit"
              className="plan-button"
              disabled={isSearchingPlaces}
            >
              {isSearchingPlaces ? 'Searching...' : 'Search places →'}
            </button>
          </form>

          <p className="budget-disclaimer">
            Searching in: {destination.trim() || 'No destination selected'}
          </p>

          {placeSearchError && (
            <p role="alert" className="over-budget">
              {placeSearchError}
            </p>
          )}

          {isSearchingPlaces && (
            <p>Finding places in {destination}...</p>
          )}

          {hasSearchedPlaces &&
            !isSearchingPlaces &&
            !placeSearchError &&
            places.length === 0 && (
              <div className="empty-state">
                <span>⌕</span>
                <h3>No places found</h3>
                <p>
                  Try another place name or check your destination.
                </p>
              </div>
            )}

          {/* PLACE RESULTS */}

          {places.length > 0 && (
            <>
              <div className="section-heading">
                <div>
                  <p className="eyebrow">DISCOVERED FOR YOU</p>
                  <h3>Places found ({places.length})</h3>
                </div>
              </div>

              <div className="place-results-grid">
                {places.map((place, index) => {
                  const latitude = String(place.latitude)
                  const longitude = String(place.longitude)

                  const mapUrl =
                    `https://www.openstreetmap.org/?mlat=${encodeURIComponent(latitude)}` +
                    `&mlon=${encodeURIComponent(longitude)}` +
                    `#map=17/${encodeURIComponent(latitude)}/${encodeURIComponent(longitude)}`

                  return (
                    <article
                      className="place-result-card"
                      key={`${latitude}-${longitude}-${index}`}
                    >
                      <div className="place-image-wrapper">
                        {place.image_url &&
                        !failedPlaceImages.has(place.image_url) ? (
                          <img
                            src={place.image_url}
                            alt={`View of ${place.name}`}
                            className="place-result-image"
                            loading="lazy"
                            onError={() =>
                              handlePlaceImageError(place.image_url)
                            }
                          />
                        ) : (
                          <div className="place-image-placeholder">
                            <span>📍</span>
                            <small>
                              {place.image_url
                                ? 'Image could not be loaded'
                                : 'Photo unavailable'}
                            </small>
                          </div>
                        )}

                        <span className="place-category-badge">
                          {place.category.replace(/_/g, ' ')}
                        </span>
                      </div>

                      <div className="place-result-content">
                        <h3>{place.name}</h3>

                        <p className="place-location">
                          📍 {place.city}, {place.country}
                        </p>

                        {place.image_attribution && (
                          <div className="place-attribution">
                            {place.image_attribution.artist && (
                              <span>
                                Photo by:{' '}
                                {place.image_attribution.artist_url ? (
                                  <a
                                    href={place.image_attribution.artist_url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                  >
                                    {place.image_attribution.artist}
                                  </a>
                                ) : (
                                  place.image_attribution.artist
                                )}
                              </span>
                            )}

                            {place.image_attribution.license && (
                              <span>
                                Licence:{' '}
                                {place.image_attribution.license_url ? (
                                  <a
                                    href={place.image_attribution.license_url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                  >
                                    {place.image_attribution.license}
                                  </a>
                                ) : (
                                  place.image_attribution.license
                                )}
                              </span>
                            )}
                          </div>
                        )}

                        {place.description_source && (
                          <a
                            href={place.description_source}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="place-source-link"
                          >
                            Description source ↗
                          </a>
                        )}

                        <div className="place-card-footer">
                          <button
                            type="button"
                            className="place-map-button"
                            onClick={() => setSelectedPlace(place)}
                          >
                            View details →
                          </button>

                          <a
                            href={mapUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="place-source-label"
                          >
                            View map ↗
                          </a>
                        </div>
                      </div>
                    </article>
                  )
                })}
              </div>

              {/* SELECTED PLACE DETAILS */}


{/* =========================================
    PREMIUM PLACE DETAILS
========================================= */}

{selectedPlace && (
  <section className="place-details-panel">

    {/* HEADER */}

    <div className="section-heading">
      <div>
        <p className="eyebrow">EXPLORE THE DESTINATION</p>
        <h3>{selectedPlace.name}</h3>
      </div>

      <button
        type="button"
        className="text-button"
        onClick={() => setSelectedPlace(null)}
      >
        ✕ Close
      </button>
    </div>

    {/* DESTINATION HERO */}

    <div className="place-details-hero">

      <div className="place-details-hero-image">
        {selectedPlace.image_url ? (
          <img
            src={selectedPlace.image_url}
            alt={`View of ${selectedPlace.name}`}
            loading="lazy"
          />
        ) : (
          <div className="place-details-image-fallback">
            <span>📍</span>
            <p>Destination photograph unavailable</p>
          </div>
        )}

        <span className="place-details-hero-category">
          {selectedPlace.category.replace(/_/g, ' ')}
        </span>
      </div>

      <div className="place-details-hero-content">
        <span className="place-details-location-label">
          <span>📍</span> DESTINATION
        </span>

        <h2>{selectedPlace.name}</h2>

        <p>
          {selectedPlace.address || 'Address not available'}
        </p>

        <a
          href={`https://www.openstreetmap.org/?mlat=${encodeURIComponent(String(selectedPlace.latitude))}&mlon=${encodeURIComponent(String(selectedPlace.longitude))}#map=17/${encodeURIComponent(String(selectedPlace.latitude))}/${encodeURIComponent(String(selectedPlace.longitude))}`}
          target="_blank"
          rel="noopener noreferrer"
          className="place-details-directions"
        >
          Get directions ↗
        </a>
      </div>
    </div>

    {/* ABOUT THE PLACE */}

    <div className="place-about-section">
      <div className="place-content-heading">
        <span>✦</span>
        <div>
          <p className="eyebrow">DISCOVER ITS STORY</p>
          <h4>About this place</h4>
        </div>
      </div>

      <p className="place-about-description">
        {selectedPlace.description ||
          'No description is currently available for this destination.'}
      </p>
    </div>

    {/* VISITOR INFORMATION */}

    <div className="place-visitor-section">

      <div className="place-content-heading">
        <span>✧</span>
        <div>
          <p className="eyebrow">PLAN YOUR VISIT</p>
          <h4>Visitor information</h4>
        </div>
      </div>

      <div className="place-details-grid">

        <div>
          <span className="place-info-icon">🏛️</span>
          <small>Category</small>
          <strong>
            {selectedPlace.category.replace(/_/g, ' ')}
          </strong>
        </div>

        <div>
          <span className="place-info-icon">🕒</span>
          <small>Opening hours</small>
          <strong>
            {selectedPlace.opening_hours || 'Not listed'}
          </strong>
        </div>

        <div>
          <span className="place-info-icon">🎟️</span>
          <small>Entry fee</small>
          <strong>
            {selectedPlace.fee === 'yes'
              ? 'Fee applies; amount not available'
              : selectedPlace.fee === 'no'
                ? 'No fee indicated by the source'
                : 'Not listed'}
          </strong>
        </div>

        <div>
          <span className="place-info-icon">♿</span>
          <small>Accessibility</small>
          <strong>
            {selectedPlace.wheelchair || 'Not listed'}
          </strong>
        </div>

        <div>
          <span className="place-info-icon">☎️</span>
          <small>Phone</small>
          <strong>
            {selectedPlace.phone || 'Not listed'}
          </strong>
        </div>

        <div>
          <span className="place-info-icon">🌐</span>
          <small>Website</small>

          {selectedPlace.website ? (
            <a
              href={selectedPlace.website}
              target="_blank"
              rel="noopener noreferrer"
            >
              Visit website ↗
            </a>
          ) : (
            <strong>Not listed</strong>
          )}
        </div>

      </div>
    </div>


    {/* NEARBY ATTRACTIONS */}

    <div className="nearby-places-section">

      <div className="nearby-places-heading">
        <div>
          <p className="eyebrow">EXPLORE MORE AROUND YOU</p>
          <h3>Nearby attractions</h3>
          <p>
            Discover interesting places around this destination.
          </p>
        </div>

        <span className="nearby-count">
          {nearbyPlaces.length} found
        </span>
      </div>

      {isLoadingNearbyPlaces && (
        <div className="nearby-places-status">
          <span className="nearby-loading-icon">✳</span>
          <p>Finding nearby attractions...</p>
        </div>
      )}

      {nearbyPlacesError && (
        <div
          className="nearby-places-status nearby-error"
          role="alert"
        >
          <span>ⓘ</span>
          <p>{nearbyPlacesError}</p>
        </div>
      )}

      {!isLoadingNearbyPlaces &&
        !nearbyPlacesError &&
        nearbyPlaces.length === 0 && (
          <div className="nearby-places-status">
            <span>📍</span>
            <p>
              No nearby attractions were found for this location.
            </p>
          </div>
        )}

      {!isLoadingNearbyPlaces &&
        !nearbyPlacesError &&
        nearbyPlaces.length > 0 && (
          <div className="nearby-places-list">

            {nearbyPlaces.map((nearbyPlace, index) => (
              <article
                className="nearby-place-card"
                key={`${nearbyPlace.source_url}-${index}`}
              >

                <div className="nearby-place-icon">
                  📍
                </div>

                <div className="nearby-place-info">
                  <h4>{nearbyPlace.name}</h4>

                  <span>
                    {nearbyPlace.category.replace(/_/g, ' ')}
                  </span>
                </div>

                <span className="nearby-place-distance">
                  {nearbyPlace.distance_metres < 1000
                    ? `${Math.round(nearbyPlace.distance_metres)} m`
                    : `${(nearbyPlace.distance_metres / 1000).toFixed(1)} km`}
                </span>

                <button
                  type="button"
                  className="nearby-place-link"
                  onClick={() =>
                    setSelectedNearbyPlace(nearbyPlace)
                  }
                >
                  Details →
                </button>

                <a
                  href={nearbyPlace.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="nearby-place-link"
                >
                  Map ↗
                </a>

              </article>
            ))}

          </div>
        )}

      <small className="nearby-places-credit">
        Nearby place data © OpenStreetMap contributors.
      </small>

    </div>

  </section>
)}

{/* =========================================
    SELECTED NEARBY ATTRACTION DETAILS
========================================= */}

{selectedNearbyPlace && (
  <div className="nearby-place-details">

    <div className="section-heading">
      <div>
        <p className="eyebrow">DISCOVER ANOTHER PLACE</p>
        <h3>{selectedNearbyPlace.name}</h3>
      </div>

      <button
        type="button"
        className="text-button"
        onClick={() => setSelectedNearbyPlace(null)}
      >
        ✕ Close
      </button>
    </div>

    {isEnrichingNearbyPlace && (
      <p>Loading photos and information...</p>
    )}

    {nearbyEnrichmentError && (
      <p className="over-budget" role="alert">
        {nearbyEnrichmentError}
      </p>
    )}

    {(() => {
      const details =
        enrichedNearbyPlaces[
          getNearbyPlaceKey(selectedNearbyPlace)
        ]

      return (
        <>
          {details?.image_url && (
            <img
              src={details.image_url}
              alt={`View of ${selectedNearbyPlace.name}`}
              className="nearby-detail-image"
              loading="lazy"
            />
          )}

          <p>
            {details?.description ||
              (isEnrichingNearbyPlace
                ? 'Place description is loading.'
                : 'No additional description is currently available.')}
          </p>

          {details?.image_attribution && (
            <div className="place-attribution">

              {details.image_attribution.artist && (
                <span>
                  Photo by:{' '}
                  {details.image_attribution.artist_url ? (
                    <a
                      href={details.image_attribution.artist_url}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      {details.image_attribution.artist}
                    </a>
                  ) : (
                    details.image_attribution.artist
                  )}
                </span>
              )}

              {details.image_attribution.license && (
                <span>
                  Licence:{' '}
                  {details.image_attribution.license_url ? (
                    <a
                      href={details.image_attribution.license_url}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      {details.image_attribution.license}
                    </a>
                  ) : (
                    details.image_attribution.license
                  )}
                </span>
              )}

            </div>
          )}

          {details?.description_source && (
            <a
              href={details.description_source}
              target="_blank"
              rel="noopener noreferrer"
              className="place-source-link"
            >
              Description source ↗
            </a>
          )}
        </>
      )
    })()}

    <div className="nearby-detail-actions">

      <button
        type="button"
        className="plan-button"
        onClick={() =>
          addNearbyPlaceToItinerary(selectedNearbyPlace)
        }
      >
        + Add to itinerary
      </button>

      <a
        href={selectedNearbyPlace.source_url}
        target="_blank"
        rel="noopener noreferrer"
        className="place-source-link"
      >
        Open original place data ↗
      </a>

    </div>

    <small className="nearby-places-credit">
      Place information and photographs are provided by their
      respective sources. Check official providers before visiting.
    </small>

  </div>
)}
              </> 
            )}


          {/* FOOD & CAFÉS DISCOVERY
              This section intentionally stays outside places.length > 0.
              It can load using browser location even before a place search. */}

          {isFoodSectionOpen && (
            <section
            className="food-discovery-section"
            id="food-discovery"
            >
              <div className="section-heading">
                <div>
                  <p className="eyebrow">
                    FOLLOW YOUR CRAVINGS
                  </p>
                  <h2>Food & cafés near you</h2>
                  <p>
                    Discover nearby restaurants, cafés, bakeries
                    and more.
                  </p>
                </div>

                <button
                  type="button"
                  className="text-button"
                  onClick={() => setIsFoodSectionOpen(false)}
                >
                  ✕ Close
                </button>
              </div>

              {/* FOOD SEARCH */}

              <div className="food-search-bar">
                <span>⌕</span>

                <input
                  type="search"
                  value={foodSearch}
                  onChange={(event) =>
                    setFoodSearch(event.target.value)
                  }
                  placeholder="Search restaurants, cuisines or food..."
                  aria-label="Search food places"
                />

                <button
                  type="button"
                  className="plan-button"
                  onClick={() => void loadFoodPlaces()}
                  disabled={isLoadingFoodPlaces}
                >
                  {isLoadingFoodPlaces
                    ? 'Refreshing...'
                    : '↻ Refresh'}
                </button>
              </div>

              {/* FOOD CATEGORY FILTERS */}

              <div className="food-category-filters">
                {(
                  [
                    'All',
                    'Restaurants',
                    'Cafés',
                    'Fast food',
                    'Bakeries',
                    'Ice cream',
                  ] as FoodCategory[]
                ).map((category) => (
                  <button
                    type="button"
                    key={category}
                    className={`food-filter-button ${
                      foodCategory === category ? 'active' : ''
                    }`}
                    onClick={() => setFoodCategory(category)}
                  >
                    {category}
                  </button>
                ))}
              </div>

              {/* LOADING */}

              {isLoadingFoodPlaces && (
                <div className="empty-state">
                  <span>🍽️</span>
                  <h3>Finding delicious places...</h3>
                  <p>
                    Searching for food places around your selected
                    location.
                  </p>
                </div>
              )}

              {/* ERROR */}

              {foodPlacesError && !isLoadingFoodPlaces && (
                <div className="empty-state" role="alert">
                  <span>📍</span>
                  <h3>Unable to find nearby food places</h3>
                  <p>{foodPlacesError}</p>

                  <button
                    type="button"
                    className="plan-button"
                    onClick={() => void loadFoodPlaces()}
                  >
                    Try again
                  </button>
                </div>
              )}

              {/* EMPTY RESULTS */}

              {!isLoadingFoodPlaces &&
                !foodPlacesError &&
                hasLoadedFoodPlaces &&
                filteredFoodPlaces.length === 0 && (
                  <div className="empty-state">
                    <span>🍜</span>
                    <h3>No matching food places found</h3>
                    <p>
                      Try another search term or select a different
                      category.
                    </p>
                  </div>
                )}

              {/* FOOD RESULTS */}

              {!isLoadingFoodPlaces &&
                !foodPlacesError &&
                filteredFoodPlaces.length > 0 && (
                  <>
                    <div className="section-heading">
                      <div>
                        <p className="eyebrow">
                          DISCOVERED NEAR YOU
                        </p>
                        <h3>
                          Food places ({filteredFoodPlaces.length})
                        </h3>
                      </div>
                    </div>

                    <div className="food-place-grid">
                      {filteredFoodPlaces.map((place, index) => {
                        const distance =
                          place.distance_metres < 1000
                            ? `${Math.round(place.distance_metres)} m away`
                            : `${(
                                place.distance_metres / 1000
                              ).toFixed(1)} km away`

                        const mapUrl =
                          `https://www.openstreetmap.org/?mlat=${place.latitude}` +
                          `&mlon=${place.longitude}` +
                          `#map=17/${place.latitude}/${place.longitude}`

                        return (
                          <article
                            className="food-place-card"
                            key={`${place.latitude}-${place.longitude}-${index}`}
                          >
                            <div className="food-place-card-content">
                              <div className="food-place-card-top">
                                <span className="food-place-icon">
                                  {place.category
                                    .toLowerCase()
                                    .includes('cafe')
                                    ? '☕'
                                    : place.category
                                        .toLowerCase()
                                        .includes('bakery')
                                      ? '🥐'
                                      : place.category
                                          .toLowerCase()
                                          .includes('ice_cream')
                                        ? '🍦'
                                        : '🍽️'}
                                </span>

                                <span className="food-place-category">
                                  {place.category.replace(/_/g, ' ')}
                                </span>
                              </div>

                              <h3>{place.name}</h3>

                              <p className="food-place-distance">
                                📍 {distance}
                              </p>

                              <div className="food-place-details">
                                <p>
                                  <b>Cuisine:</b>{' '}
                                  {place.cuisine || 'Not listed'}
                                </p>

                                <p>
                                  <b>Opening hours:</b>{' '}
                                  {place.opening_hours || 'Not listed'}
                                </p>

                                <p>
                                  <b>Price:</b>{' '}
                                  {place.price !== null &&
                                  Number.isFinite(Number(place.price))
                                    ? formatCurrency(place.price)
                                    : 'Price not available'}
                                </p>
                              </div>

                              <div className="food-place-features">
                                {place.takeaway === true && (
                                  <span>🥡 Takeaway</span>
                                )}

                                {place.delivery === true && (
                                  <span>🛵 Delivery</span>
                                )}

                                {place.outdoor_seating === true && (
                                  <span>🌿 Outdoor seating</span>
                                )}
                              </div>

                              <div className="food-place-actions">
                                <button
                                  type="button"
                                  className="plan-button"
                                  onClick={() =>
                                    addFoodPlaceToItinerary(place)
                                  }
                                >
                                  + Add to itinerary
                                </button>

                                <a
                                  href={mapUrl}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                >
                                  View map ↗
                                </a>
                              </div>

                              <div className="food-place-contact">
                                {place.website && (
                                  <a
                                    href={place.website}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                  >
                                    Website ↗
                                  </a>
                                )}

                                {place.phone && (
                                  <a href={`tel:${place.phone}`}>
                                    {place.phone}
                                  </a>
                                )}

                                {place.source_url && (
                                  <a
                                    href={place.source_url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                  >
                                    Source ↗
                                  </a>
                                )}
                              </div>
                            </div>
                          </article>
                        )
                      })}
                    </div>
                  </>
                )}

              <small className="food-data-credit">
                Food-place information is provided by the
                respective data sources. Opening hours, facilities
                and prices may be incomplete or outdated. Confirm
                details with the venue before visiting.
              </small>
            </section>
          )}

{/* EVENTS & FESTIVALS DISCOVERY */}


{isEventsSectionOpen && (
  <section
    id="events-discovery"
    className="discovery-section"
  >
    <div className="section-heading">
      <div>
        <p className="eyebrow">MAKE IT A SPECIAL DAY</p>
        <h2>Events & festivals</h2>
        <p>
          Discover concerts, cultural programmes,
          dandiya nights and local celebrations near you.
        </p>
      </div>

      <button
        type="button"
        className="close-section-button"
        onClick={() => setIsEventsSectionOpen(false)}
      >
        Close
      </button>
    </div>

    {/* EVENT FILTERS */}

    <div className="event-search-panel">
      <div className="event-filter">
        <label htmlFor="event-category">
          Event category
        </label>

        <select
          id="event-category"
          value={eventCategory}
          onChange={(event) =>
            setEventCategory(event.target.value)
          }
        >
          <option value="">All events</option>
          <option value="concerts">Concerts</option>
          <option value="festivals">Festivals</option>
          <option value="performing-arts">Performing arts</option>
          <option value="community">Community</option>
          <option value="sports">Sports</option>
          <option value="expos">Expos</option>
          <option value="conferences">Conferences</option>
        </select>
      </div>

      <div className="event-filter">
        <label htmlFor="event-radius">
          Search radius
        </label>

        <select
          id="event-radius"
          value={eventRadius}
          onChange={(event) =>
            setEventRadius(Number(event.target.value))
          }
        >
          <option value={5}>Within 5 km</option>
          <option value={10}>Within 10 km</option>
          <option value={25}>Within 25 km</option>
          <option value={50}>Within 50 km</option>
        </select>
      </div>

      <div className="event-filter">
        <label htmlFor="event-days">
          When
        </label>

        <select
          id="event-days"
          value={eventDays}
          onChange={(event) =>
            setEventDays(Number(event.target.value))
          }
        >
          <option value={7}>Next 7 days</option>
          <option value={14}>Next 14 days</option>
          <option value={30}>Next 30 days</option>
          <option value={60}>Next 60 days</option>
        </select>
      </div>

      <button
        type="button"
        className="plan-button event-search-button"
        onClick={() => void loadEvents()}
        disabled={isLoadingEvents}
      >
        {isLoadingEvents
          ? 'Finding events...'
          : '✦ Find events'}
      </button>
    </div>

    <p className="event-location-note">
      📍 Searching around your selected place or browser location.
    </p>

    {/* LOADING STATE */}

    {isLoadingEvents && (
      <div className="discovery-empty-state">
        <span className="discovery-empty-icon">🎊</span>
        <h3>Finding exciting events...</h3>
        <p>
          Searching for events and festivals in your selected area.
        </p>
      </div>
    )}

    {/* ERROR STATE */}

    {!isLoadingEvents && eventError && (
      <div className="discovery-empty-state">
        <span className="discovery-empty-icon">⚠️</span>
        <h3>We couldn't load events</h3>
        <p>{eventError}</p>

        <button
          type="button"
          className="secondary-button"
          onClick={() => void loadEvents()}
        >
          Try again
        </button>
      </div>
    )}

    {/* NO RESULTS STATE */}

    {!isLoadingEvents &&
      !eventError &&
      hasSearchedEvents &&
      events.length === 0 && (
        <div className="discovery-empty-state">
          <span className="discovery-empty-icon">🎭</span>
          <h3>No events found nearby</h3>
          <p>
            Try increasing your search radius or selecting
            another event category.
          </p>
        </div>
      )}

    {/* INITIAL STATE */}

    {!isLoadingEvents &&
      !eventError &&
      !hasSearchedEvents && (
        <div className="discovery-empty-state">
          <span className="discovery-empty-icon">🎊</span>
          <h3>Your next experience awaits!</h3>
          <p>
            Choose your preferences and find events happening
            around your location.
          </p>
        </div>
      )}

    {/* EVENT RESULTS */}

    {!isLoadingEvents &&
      !eventError &&
      events.length > 0 && (
        <>
          <div className="event-results-heading">
            <h3>Events around you</h3>
            <span>
              {events.length} event{events.length !== 1 ? 's' : ''} found
            </span>
          </div>

          <div className="event-results-grid">
            {events.map((event) => (
              <article
                className="event-card"
                key={event.id}
              >
                <div className="event-card-top">
                  <span className="event-card-icon">🎉</span>

                  <span className="event-category">
                    {event.category.replace(/-/g, ' ')}
                  </span>
                </div>

                <h3>{event.title}</h3>

                {event.description && (
                  <p className="event-description">
                    {event.description}
                  </p>
                )}

                <div className="event-details">
                  <p>
                    <span>📅</span>
                    {(() => {
  if (!event.start) {
    return 'Date to be announced'
  }

  const eventDate = new Date(event.start)

  return Number.isFinite(eventDate.getTime())
    ? eventDate.toLocaleString('en-IN', {
        dateStyle: 'medium',
        timeStyle: 'short',
      })
    : 'Date to be announced'
})()}
                  </p>

                  {event.venue && (
                    <p>
                      <span>📍</span>
                      {event.venue}
                    </p>
                  )}

                  {event.address && (
                    <p>
                      <span>🏠</span>
                      {event.address}
                    </p>
                  )}

                  {event.city && (
                    <p>
                      <span>🌆</span>
                      {event.city}
                    </p>
                  )}

                  {typeof event.distance_km === 'number' && (
                    <p>
                      <span>📏</span>
                      {event.distance_km.toFixed(1)} km away
                    </p>
                  )}
                </div>

                <div className="event-card-footer">
                  <span>
                    Source: {event.source}
                  </span>
                </div>
              </article>
            ))}
          </div>
        </>
      )}
  </section>
)}

        </section>




{/* MOVIES & ENTERTAINMENT DISCOVERY */}

{isMoviesSectionOpen && (
  <section
    id="movies-discovery"
    className="discovery-section movies-discovery-section"
  >
    <div className="section-heading">
      <div>
        <p className="eyebrow">YOUR NEXT MOVIE OUTING</p>
        <h2>Movies & entertainment</h2>
        <p>
          Turn your movie plans into a memorable outing.
          Explore cinema experiences and plan what comes next.
        </p>
      </div>

      <button
        type="button"
        className="close-section-button"
        onClick={() => setIsMoviesSectionOpen(false)}
        aria-label="Close movies and entertainment"
      >
        Close
      </button>
    </div>

    {/* ================================================== */}
    {/* 1. TMDB MOVIE DISCOVERY */}
    {/* ================================================== */}

    <div className="tmdb-discovery-section">
      <div className="tmdb-section-heading">
        <p className="eyebrow">EXPLORE THE BIG SCREEN</p>
        <h3>Discover movies</h3>
        <p>
          Explore movies playing, arriving soon and trending worldwide.
        </p>
      </div>

      {/* MOVIE SEARCH */}

      <div className="tmdb-search-bar">
        <input
          type="text"
          value={movieSearch}
          onChange={(event) => setMovieSearch(event.target.value)}
          placeholder="Search for a movie title..."
          aria-label="Search movie title"
        />

        <button
          type="button"
          className="movie-search-button"
          onClick={() => {
            void searchTMDBMovies(movieSearch, 1)
          }}
          disabled={
            isLoadingTMDB ||
            movieSearch.trim().length < 2
          }
        >
          {isLoadingTMDB ? 'Searching...' : '🔍 Search Movies'}
        </button>
      </div>

      {/* MOVIE CATEGORY TABS */}

      <div className="tmdb-category-tabs">
        <button
          type="button"
          className={tmdbCategory === 'now_playing' ? 'active' : ''}
          onClick={() => {
            void loadTMDBMovies('now_playing', 1)
          }}
        >
          Now Playing
        </button>

        <button
          type="button"
          className={tmdbCategory === 'upcoming' ? 'active' : ''}
          onClick={() => {
            void loadTMDBMovies('upcoming', 1)
          }}
        >
          Upcoming
        </button>

        <button
          type="button"
          className={tmdbCategory === 'popular' ? 'active' : ''}
          onClick={() => {
            void loadTMDBMovies('popular', 1)
          }}
        >
          Popular
        </button>
      </div>

      {/* LOADING */}

      {isLoadingTMDB && (
        <div className="movie-loading">
          <p>🍿 Discovering movies...</p>
        </div>
      )}

      {/* ERROR */}

      {tmdbError && (
        <div className="movie-error">
          {tmdbError}
        </div>
      )}

      {/* MOVIE RESULTS */}

      {!isLoadingTMDB &&
        !tmdbError &&
        tmdbMovies.length > 0 && (
          <>
            <div className="movie-results-heading">
              <h3>
                {tmdbCategory === 'now_playing'
                  ? 'Now Playing'
                  : tmdbCategory === 'upcoming'
                    ? 'Coming Soon'
                    : 'Popular Movies'}
              </h3>

              <p>
                {tmdbTotalResults.toLocaleString()} movies found
              </p>
            </div>

            <div className="movie-results-grid tmdb-movie-grid">
              {tmdbMovies.map((movie) => (
                <article
                  className="movie-result-card tmdb-movie-card"
                  key={movie.id}
                >
                  {movie.poster ? (
                    <img
                      src={movie.poster}
                      alt={`${movie.title} poster`}
                      className="movie-poster"
                      loading="lazy"
                    />
                  ) : (
                    <div className="movie-poster-placeholder">
                      🎬
                      <span>Poster unavailable</span>
                    </div>
                  )}

                  <div className="movie-result-info">
                    <h4>{movie.title}</h4>

                    <p>
                      {movie.release_date
                        ? new Date(
                            `${movie.release_date}T00:00:00`
                          ).toLocaleDateString('en-IN', {
                            day: 'numeric',
                            month: 'short',
                            year: 'numeric',
                          })
                        : 'Release date unavailable'}
                    </p>

                    <p>
                      ⭐{' '}
                      {movie.rating != null && movie.rating > 0
                        ? movie.rating.toFixed(1)
                        : 'Not rated'}
                    </p>

                    <p>
                      {movie.genres.length > 0
                        ? movie.genres.join(' • ')
                        : 'Genre information unavailable'}
                    </p>

                    <button
                      type="button"
                      className="movie-search-button"
                      onClick={() => {
                        void loadTMDBMovieDetails(movie.id)
                      }}
                    >
                      View Details
                    </button>
                  </div>
                </article>
              ))}
            </div>

            {/* PAGINATION */}

            <div className="movie-pagination">
              <button
                type="button"
                onClick={() => {
                  void loadTMDBMovies(
                    tmdbCategory,
                    tmdbPage - 1
                  )
                }}
                disabled={tmdbPage <= 1 || isLoadingTMDB}
              >
                ← Previous
              </button>

              <span>
                Page {tmdbPage} of {tmdbTotalPages}
              </span>

              <button
                type="button"
                onClick={() => {
                  void loadTMDBMovies(
                    tmdbCategory,
                    tmdbPage + 1
                  )
                }}
                disabled={
                  tmdbPage >= tmdbTotalPages ||
                  isLoadingTMDB
                }
              >
                Next →
              </button>
            </div>
          </>
        )}

      {!isLoadingTMDB &&
        !tmdbError &&
        tmdbMovies.length === 0 && (
          <p>No movies available in this category.</p>
        )}

      <p className="movies-disclaimer">
        Movie information provided by TMDB. Discovery results do not
        guarantee current theatre availability in Hyderabad.
      </p>

      {/* ================================================== */}
      {/* 2. SELECTED MOVIE DETAILS */}
      {/* ================================================== */}

      {isLoadingMovieDetails && (
        <div className="movie-loading">
          <p>🎬 Loading movie details...</p>
        </div>
      )}

      {movieDetailsError && (
        <div className="movie-error">
          {movieDetailsError}
        </div>
      )}

      {selectedTMDBMovie && (
        <div
          className="tmdb-movie-details"
          id="tmdb-movie-details"
        >
          {selectedTMDBMovie.backdrop && (
            <img
              src={selectedTMDBMovie.backdrop}
              alt={`${selectedTMDBMovie.title} backdrop`}
              className="tmdb-details-backdrop"
            />
          )}

          <div className="tmdb-details-content">
            <div className="tmdb-details-poster">
              {selectedTMDBMovie.poster ? (
                <img
                  src={selectedTMDBMovie.poster}
                  alt={`${selectedTMDBMovie.title} poster`}
                />
              ) : (
                <div className="movie-poster-placeholder">
                  🎬
                </div>
              )}
            </div>

            <div className="tmdb-details-info">
              <p className="eyebrow">MOVIE DETAILS</p>

              <h3>{selectedTMDBMovie.title}</h3>

              <p>
                {selectedTMDBMovie.release_date ||
                  'Release date unavailable'}
                {' • '}
                {selectedTMDBMovie.runtime
                  ? `${selectedTMDBMovie.runtime} minutes`
                  : 'Runtime unavailable'}
              </p>

              <p>
                ⭐{' '}
                {selectedTMDBMovie.rating != null &&
                selectedTMDBMovie.rating > 0
                  ? selectedTMDBMovie.rating.toFixed(1)
                  : 'Not rated'}
              </p>

              <p className="tmdb-detail-genres">
                {selectedTMDBMovie.genres.length > 0
                  ? selectedTMDBMovie.genres.join(' • ')
                  : 'Genres unavailable'}
              </p>

              <h4>About this movie</h4>

              <p>
                {selectedTMDBMovie.overview ||
                  'No movie description available.'}
              </p>

              <p>
                Status: {selectedTMDBMovie.status || 'Unavailable'}
              </p>

              {/* SELECT MOVIE AND SCROLL TO PLANNER */}

              <button
                type="button"
                className="movie-plan-button"
                onClick={() => {
                  setMovieSearch(selectedTMDBMovie.title)

                  document
                    .getElementById('movie-outing-planner')
                    ?.scrollIntoView({
                      behavior: 'smooth',
                      block: 'center',
                    })
                }}
              >
                Use this movie for my outing
              </button>
            </div>
          </div>

          {/* MOVIE TRAILERS */}

          <div className="tmdb-trailers">
            <h4>🎥 Movie trailers</h4>

            {selectedTMDBMovie.trailers.length > 0 ? (
              <div className="tmdb-trailer-list">
                {selectedTMDBMovie.trailers.map((trailer) => (
                  <div
                    className="tmdb-trailer-item"
                    key={trailer.key}
                  >
                    <div>
                      <strong>{trailer.name}</strong>
                      <p>
                        {trailer.type}
                        {trailer.official ? ' • Official' : ''}
                      </p>
                    </div>

                    {trailer.url && (
                      <a
                        href={trailer.url}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        Watch trailer ↗
                      </a>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <p>No trailers are currently available.</p>
            )}
          </div>
        </div>
      )}
    </div>

    {/* ================================================== */}
    {/* 3. MOVIE OUTING PLANNER */}
    {/* ================================================== */}

    <div
      className="movie-outing-planner"
      id="movie-outing-planner"
    >
      <div className="movie-outing-heading">
        <div>
          <p className="eyebrow">MAKE IT A MOVIE DAY</p>
          <h3>Plan your cinema outing</h3>
          <p>
            Choose a movie from discovery and turn it into
            a complete outing.
          </p>
        </div>

        <span className="movie-outing-icon">🍿</span>
      </div>

      <div className="movie-outing-form">
        <div className="movie-selected-field">
          <label>Selected movie</label>

          <div className="selected-movie-value">
            {movieSearch.trim()
              ? `🎬 ${movieSearch}`
              : 'Choose a movie using View Details above'}
          </div>
        </div>

        <div>
          <label htmlFor="movie-outing-type">
            Outing preference
          </label>

          <select
            id="movie-outing-type"
            value={movieOutingType}
            onChange={(event) =>
              setMovieOutingType(event.target.value)
            }
          >
            <option>Movie only</option>
            <option>Movie + Dinner</option>
            <option>Movie + Food</option>
            <option>Movie + Café</option>
          </select>
        </div>

        <button
          type="button"
          className="movie-plan-button"
          onClick={planMovieOuting}
          disabled={!movieSearch.trim()}
        >
          ✨ Plan my outing
        </button>
      </div>
    </div>

    {/* ================================================== */}
    {/* 4. OMDb MOVIE SEARCH RESULTS */}
    {/* ================================================== */}

    {isLoadingMovies && (
      <div className="movie-loading">
        <p>🍿 Discovering movies...</p>
      </div>
    )}

    {movieError && (
      <div className="movie-error">
        {movieError}
      </div>
    )}

    {!isLoadingMovies &&
      hasSearchedMovies &&
      !movieError && (
        <div className="movie-results-section">
          <div className="movie-results-heading">
            <h3>Movie search results</h3>
            <p>{movieTotalResults} movies found</p>
          </div>

          {movies.length > 0 ? (
            <>
              <div className="movie-results-grid">
                {movies.map((movie) => (
                  <article
                    className="movie-result-card"
                    key={movie.imdb_id}
                  >
                    {movie.poster ? (
                      <img
                        src={movie.poster}
                        alt={`${movie.title} poster`}
                        className="movie-poster"
                        loading="lazy"
                      />
                    ) : (
                      <div className="movie-poster-placeholder">
                        🎬
                        <span>Poster unavailable</span>
                      </div>
                    )}

                    <div className="movie-result-info">
                      <h4>{movie.title}</h4>
                      <p>{movie.year}</p>

                      <span className="movie-source">
                        Source: {movie.source}
                      </span>
                    </div>
                  </article>
                ))}
              </div>

              <div className="movie-pagination">
                <button
                  type="button"
                  onClick={() =>
                    void searchMovies(moviePage - 1)
                  }
                  disabled={
                    moviePage <= 1 || isLoadingMovies
                  }
                >
                  ← Previous
                </button>

                <span>
                  Page {moviePage} of{' '}
                  {Math.ceil(movieTotalResults / 10)}
                </span>

                <button
                  type="button"
                  onClick={() =>
                    void searchMovies(moviePage + 1)
                  }
                  disabled={
                    moviePage >=
                      Math.ceil(movieTotalResults / 10) ||
                    isLoadingMovies
                  }
                >
                  Next →
                </button>
              </div>
            </>
          ) : (
            <p>No movies found. Try another title.</p>
          )}
        </div>
      )}

    {/* FOOTER */}

    <div className="movies-status">
      Cinema planning available · Live listings not connected
    </div>

    <p className="movies-disclaimer">
      Current releases, theatre availability, showtimes and
      ticket prices are not verified by TripCraft AI.
      Please confirm them with official cinema providers.
    </p>
  </section>
)}




        {/* ITINERARY */}

        <section className="section-block" id="itinerary">
          <div className="section-heading">
            <div>
              <p className="eyebrow">YOUR PERSONAL PLAN</p>
              <h2>
                {tripRequest
                  ? 'Your outing, shaped by you'
                  : 'Your itinerary starts here'}
              </h2>
            </div>

            {activities.length > 0 && (
              <button
                className="text-button"
                type="button"
                onClick={() =>
                  setShowAddActivity((value) => !value)
                }
              >
                + Add activity
              </button>
            )}
          </div>

          {!tripRequest && (
            <div className="empty-state">
              <span>✧</span>
              <h3>Make a little room for adventure</h3>
              <p>
                Enter a trip idea above, or choose one of the
                suggestions to get started.
              </p>
            </div>
          )}

          {tripRequest && (
            <>
              <div className="plan-notice">
                <b>Destination:</b> {planDestination}
                <br />
                <b>Your request:</b> {tripRequest}
                <p>
                  {planDataType ||
                    'Itinerary information and costs require verification.'}
                </p>
              </div>

              {showAddActivity && (
                <div className="add-activity-form">
                  <input
                    type="text"
                    value={newActivity}
                    onChange={(event) =>
                      setNewActivity(event.target.value)
                    }
                    placeholder="Activity name"
                    aria-label="Activity name"
                    autoComplete="off"
                  />

                  <input
                    type="text"
                    value={newTime}
                    onChange={(event) =>
                      setNewTime(event.target.value)
                    }
                    placeholder="Time (e.g. 7:00 PM)"
                    aria-label="Activity time"
                    autoComplete="off"
                  />

                  <input
                    type="number"
                    min="0"
                    value={newCost}
                    onChange={(event) =>
                      setNewCost(event.target.value)
                    }
                    placeholder="Estimated cost ₹"
                    aria-label="Estimated activity cost"
                  />

                  <button type="button" onClick={addActivity}>
                    Add
                  </button>
                </div>
              )}

              <div className="itinerary-list">
                {activities.map((activity, index) => (

<article
  className="itinerary-item"
  key={activity.id}
>
  <div className="timeline-marker">
    {index + 1}
  </div>

  <div className="activity-content">
    {editingActivityId === activity.id ? (
      <div className="activity-edit-form">
        <input
          type="text"
          value={editActivityTitle}
          onChange={(event) =>
            setEditActivityTitle(event.target.value)
          }
          placeholder="Activity name"
          aria-label="Edit activity name"
        />

        <input
          type="text"
          value={editActivityTime}
          onChange={(event) =>
            setEditActivityTime(event.target.value)
          }
          placeholder="Activity time"
          aria-label="Edit activity time"
        />

        <input
          type="text"
          value={editActivityCategory}
          onChange={(event) =>
            setEditActivityCategory(event.target.value)
          }
          placeholder="Category"
          aria-label="Edit activity category"
        />

        <input
          type="text"
          value={editActivityDuration}
          onChange={(event) =>
            setEditActivityDuration(event.target.value)
          }
          placeholder="Duration"
          aria-label="Edit activity duration"
        />

        <div className="activity-edit-actions">
          <button type="button" onClick={saveEditedActivity}>
            Save
          </button>

          <button type="button" onClick={cancelEditingActivity}>
            Cancel
          </button>
        </div>
      </div>
    ) : (
      <>
        <div className="activity-meta">
          {activity.time} · {activity.duration}
        </div>

        <h3>{activity.title}</h3>

        <span className="activity-category">
          {activity.category}
        </span>
      </>
    )}
  </div>

  <div className="activity-cost">
    {activity.cost === null ? (
      <div className="activity-cost-editor">
        <span>Price unavailable</span>

        <input
          type="number"
          min="0"
          step="1"
          placeholder="Enter ₹"
          aria-label={`Enter cost for ${activity.title}`}
          value={costEdits[activity.id] ?? ''}
          onChange={(event) =>
            setCostEdits((previous) => ({
              ...previous,
              [activity.id]: event.target.value,
            }))
          }
        />

        <button
          type="button"
          onClick={() => confirmActivityCost(activity.id)}
        >
          Confirm price
        </button>
      </div>
    ) : (
      formatCurrency(activity.cost)
    )}
  </div>

  <div className="activity-actions">
    <button
      type="button"
      onClick={() => moveActivity(activity.id, -1)}
      disabled={index === 0 || editingActivityId !== null}
      aria-label={`Move ${activity.title} up`}
      title="Move up"
    >
      ↑
    </button>

    <button
      type="button"
      onClick={() => moveActivity(activity.id, 1)}
      disabled={
        index === activities.length - 1 ||
        editingActivityId !== null
      }
      aria-label={`Move ${activity.title} down`}
      title="Move down"
    >
      ↓
    </button>

    <button
      type="button"
      onClick={() => startEditingActivity(activity)}
      disabled={editingActivityId !== null}
      aria-label={`Edit ${activity.title}`}
      title="Edit activity"
    >
      Edit
    </button>

    <button
      className="remove-button"
      type="button"
      onClick={() => removeActivity(activity.id)}
      disabled={editingActivityId !== null}
      aria-label={`Remove ${activity.title}`}
      title="Remove activity"
    >
      ×
    </button>
  </div>
</article>

                ))}

                {activities.length === 0 && (
                  <div className="empty-state">
                    <span>✧</span>
                    <h3>No activities yet</h3>
                    <p>
                      Add an activity or generate a new itinerary.
                    </p>
                  </div>
                )}
              </div>

              <div className="plan-actions">
                <button
                  className="secondary-button"
                  type="button"
                  onClick={() =>
                    setShowAddActivity((value) => !value)
                  }
                >
                  + Add activity
                </button>

                <button
                  className="plan-button"
                  type="button"
                  onClick={() => void saveCurrentTrip()}
                  disabled={
                    isSaving ||
                    activities.length === 0 ||
                    hasUnknownCosts
                  }
                >
                  {isSaving
                    ? 'Saving...'
                    : hasUnknownCosts
                      ? 'Confirm prices to save'
                      : activeSavedTripId !== null
                        ? '♡ Update saved plan'
                        : '♡ Save this plan'}
                </button>
              </div>

              {hasUnknownCosts && (
                <p className="budget-disclaimer">
                  Some activity prices are unavailable. Confirm or
                  enter those prices before saving this trip.
                </p>
              )}

              {saved && (
                <p className="saved-message">
                  ✓ Your trip has been saved to your account.
                </p>
              )}
            </>
          )}
        </section>

        {/* SAVED TRIPS */}

        <section
          className="section-block saved-trips-section"
          id="saved-trips"
        >
          <div className="section-heading">
            <div>
              <p className="eyebrow">YOUR TRAVEL COLLECTION</p>
              <h2>My saved trips</h2>
              <p className="saved-trips-subtitle">
                Your favourite plans, all in one place.
              </p>
            </div>

            <button
              className="text-button"
              type="button"
              onClick={() => void loadSavedTrips()}
              disabled={isLoadingTrips}
            >
              {isLoadingTrips ? 'Loading...' : '↻ Refresh'}
            </button>
          </div>

          {isLoadingTrips && (
            <p className="saved-trips-loading">
              Loading your saved trips...
            </p>
          )}

          {!isLoadingTrips && savedTrips.length === 0 && (
            <div className="empty-state">
              <span>♡</span>
              <h3>Your collection starts here</h3>
              <p>
                Save an itinerary and it will be waiting for you here.
              </p>
            </div>
          )}

          {!isLoadingTrips && savedTrips.length > 0 && (
            <div className="saved-trip-grid">
              {savedTrips.map((trip) => (
                <article
                  className="saved-trip-card"
                  key={trip.id}
                >
                  <div className="saved-trip-card-top">
                    <span className="saved-trip-icon">✳</span>
                    <span className="saved-trip-label">
                      SAVED TRIP
                    </span>
                  </div>

                  <h3 className="saved-trip-title">
                    {trip.title}
                  </h3>

                  <p className="saved-trip-destination">
                    <span>📍</span> {trip.destination}
                  </p>

                  <div className="saved-trip-details">
                    <div>
                      <small>YOUR BUDGET</small>
                      <strong>{formatCurrency(trip.budget)}</strong>
                    </div>

                    <div>
                      <small>ESTIMATED COST</small>
                      <strong>
                        {trip.estimated_total !== null
  ? formatCurrency(trip.estimated_total)
  : 'Total unavailable'}
                      </strong>
                    </div>
                  </div>

                  <div className="saved-trip-footer">
                    <span>
                      ▤ {trip.activities.length} activities
                    </span>

                    <button
                      type="button"
                      className="saved-trip-open"
                      onClick={() => openSavedTrip(trip)}
                    >
                      Open trip <span>→</span>
                    </button>
                  </div>

                  <button
                    type="button"
                    className="saved-trip-delete"
                    onClick={() => void deleteSavedTrip(trip.id)}
                  >
                    Delete trip
                  </button>
                </article>
              ))}
            </div>
          )}
        </section>

        {/* BUDGET PLANNER */}

        <section className="section-block" id="budget">
          <div className="section-heading">
            <div>
              <p className="eyebrow">SPEND WITH CONFIDENCE</p>
              <h2>Your budget planner</h2>
            </div>
          </div>

          <div className="budget-card">
            <div className="budget-topline">
              <div>
                <small>Your budget</small>
                <h3>{formatCurrency(budget)}</h3>
              </div>

              <div>
                <small>
                  {hasUnknownCosts
                    ? 'Known-cost subtotal'
                    : 'Planned estimate'}
                </small>
                <h3>{formatCurrency(total)}</h3>
              </div>
            </div>

            <label htmlFor="budget-slider">
              Adjust your total budget
            </label>

            <input
              id="budget-slider"
              className="budget-slider"
              type="range"
              min="200"
              max="10000"
              step="100"
              value={Math.min(Math.max(budget, 200), 10000)}
              onChange={(event) => {
                setBudget(Number(event.target.value))
                setSaved(false)
              }}
            />

            <div className="budget-scale">
              <span>₹200</span>
              <span>₹10,000</span>
            </div>

            <div className="budget-progress">
              <div style={{ width: `${progress}%` }} />
            </div>

            <div className="budget-bottom">
              <span>
                {hasUnknownCosts
                  ? 'Remaining before unknown costs'
                  : remaining >= 0
                    ? 'Remaining budget'
                    : 'Over budget'}
              </span>

              <b className={remaining < 0 ? 'over-budget' : ''}>
                {remaining < 0 ? '−' : ''}
                {formatCurrency(Math.abs(remaining))}
              </b>
            </div>

            <p className="budget-disclaimer">
              The planned estimate updates when you add or remove
              activities. AI-generated costs are estimates, not
              verified market prices. Transport, taxes, tickets and
              current offers are not verified.
            </p>

            {hasUnknownCosts && (
              <p className="budget-disclaimer">
                Some activity prices are unavailable. The displayed
                subtotal includes only activities with known costs.
                Your actual trip cost may be higher.
              </p>
            )}

            <button
              type="button"
              className="plan-button"
              onClick={() => void optimizeCurrentBudget()}
              disabled={
                isOptimizingBudget ||
                isPlanning ||
                activities.length === 0
              }
            >
              {isOptimizingBudget
                ? 'Optimizing budget...'
                : '✨ Optimize Budget →'}
            </button>
          </div>
        </section>

{/* FOUNDER SECTION */}

<section className="founder-section">
  <div className="founder-glow founder-glow-one" />
  <div className="founder-glow founder-glow-two" />

  <div className="founder-content">
    <p className="founder-eyebrow">
      THE MIND BEHIND THE JOURNEY
    </p>

    <div className="founder-profile">
      <div className="founder-portrait">
        <span>S</span>
        <span className="founder-sparkle">✳</span>
      </div>

      <div className="founder-name-block">
        <span className="founder-label">MEET THE FOUNDER</span>
        <h2>Shreya Saluvadi</h2>
        <p className="founder-role">Founder & Developer</p>
      </div>
    </div>

    <div className="founder-divider" />

    <p className="founder-intro">
      The person behind TripCraft AI, bringing together
      technology, creativity and a love for discovering
      meaningful travel experiences.
    </p>

    <div className="founder-education">
      <span className="founder-education-icon">✧</span>
      <div>
        <span>EDUCATION</span>
        <p>M.Sc. Data Science · RBVRR Women's College</p>
      </div>
    </div>

    <p className="founder-tagline">
      A student project created with curiosity,
      creativity and technology.
    </p>

    <p className="founder-signature">
      Built with curiosity. Designed for discovery.
    </p>
  </div>

  <div className="founder-footer">
    <span>✳ TripCraft AI</span>
    <span>© 2026 TripCraft AI</span>
  </div>
</section>


        {/* FOOTER */}

        <footer className="footer">
          <span>✳ TripCraft AI</span>
          <span>Explore more. Plan smarter.</span>

          <span className="demo-note">
            Event listings available · Live bookings and cinema showtimes not connected
          </span>
        </footer>
      </main>

      {/* TRIP COMPANION */}

      <aside className="assistant-panel" id="companion">
        <div className="assistant-header">
          <div>
            <span className="assistant-mark">✳</span>
            <div>
              <b>Your trip companion</b>
              <small>TripCraft AI</small>
            </div>
          </div>

          <span className="status-dot" />
        </div>

        {/* CONNECTION STATUS */}

        <div className="assistant-status">
          <span className="status-dot" />

          {backendStatus === 'Connected'
            ? 'Backend connected · AI availability checked when chatting'
            : backendStatus}
        </div>

        <div className="chat-content">
          <div className="day-label">YOUR PLANNING SPACE</div>

          {/* WELCOME MESSAGE */}

          <div className="assistant-welcome">
            <div className="bot-avatar">✳</div>

            <div>
              <b>Hi! ✨</b>

              <p>
                Ask me about destinations, outing ideas and
                budget-friendly experiences. I can answer using
                Gemini and help you manage your itinerary.
              </p>
            </div>
          </div>

          {/* CHAT SUGGESTIONS */}

          <div className="chat-suggestions">
            <button
              type="button"
              onClick={() => scrollToSection('budget')}
            >
              💸 Adjust my budget
            </button>

            <button
              type="button"
              onClick={() => {
                setPrompt('Plan a festive night out')
                scrollToSection('home')
              }}
            >
              🎉 Plan a festive night
            </button>

            <button
              type="button"
              onClick={() => scrollToSection('itinerary')}
            >
              🗺️ Edit my itinerary
            </button>
          </div>

          {/* LIVE PLAN SUMMARY */}

          <div className="live-plan-summary">
            <b>Your current plan</b>

            <div>
              <span>Total budget</span>
              <strong>{formatCurrency(budget)}</strong>
            </div>

            <div>
              <span>
                {hasUnknownCosts
                  ? 'Known-cost subtotal'
                  : 'Planned estimate'}
              </span>
              <strong>{formatCurrency(total)}</strong>
            </div>

            <div>
              <span>
                {hasUnknownCosts
                  ? 'Remaining before unknown costs'
                  : remaining >= 0
                    ? 'Remaining budget'
                    : 'Over budget'}
              </span>

              <strong className={remaining < 0 ? 'over-budget' : ''}>
                {remaining < 0 ? '−' : ''}
                {formatCurrency(Math.abs(remaining))}
              </strong>
            </div>

            <small>
              {activities.length} activities in your itinerary
            </small>
          </div>


{/* CHAT MESSAGES */}

<div
  className="chat-messages"
  aria-live="polite"
  aria-busy={isChatLoading}
>
  {chatReplies.map((reply, index) => {
    const isUserMessage = reply.startsWith('You:')
    const message = isUserMessage
      ? reply.replace(/^You:\s*/, '')
      : reply

    return (
      <div
        className={`chat-message ${
          isUserMessage ? 'user-message' : 'assistant-message'
        }`}
        key={`${index}-${reply}`}
      >
        {!isUserMessage && (
          <div className="message-avatar">✳</div>
        )}

        <div className="message-content">
          <span className="message-sender">
            {isUserMessage ? 'You' : 'TripCraft AI'}
          </span>

          <div className="chat-reply">
            {isUserMessage ? (
              <p>{message}</p>
            ) : (
              <ReactMarkdown>{message}</ReactMarkdown>
            )}
          </div>
        </div>
      </div>
    )
  })}

  {isChatLoading && (
    <div className="chat-message assistant-message">
      <div className="message-avatar">✳</div>

      <div className="message-content">
        <span className="message-sender">TripCraft AI</span>

        <div className="chat-typing" aria-label="TripCraft AI is typing">
          <span />
          <span />
          <span />
        </div>
      </div>
    </div>
  )}
</div>


          {/* TRUST NOTE */}

          <div className="trust-note">
            <span>ⓘ</span>

            <p>
              <b>Clear and honest planning</b>
              <br />
              Event listings may be available, but live event availability,
              cinema showtimes, bookings and prices are not verified.
            </p>
          </div>
        </div>

        {/* CHAT INPUT */}

        <form
          className="chat-composer"
          onSubmit={(event) => {
            event.preventDefault()
            void sendChat()
          }}
        >
          <input
            aria-label="Chat message"
            placeholder="Ask about your plan..."
            value={chatMessage}
            onChange={(event) => setChatMessage(event.target.value)}
          />

          <button
            type="submit"
            aria-label="Send message"
            disabled={isChatLoading || !chatMessage.trim()}
          >
            {isChatLoading ? '…' : '↑'}
          </button>

          <small>
            Check details with official providers before booking.
          </small>
        </form>
      </aside>
    </div>
  )
}

// --------------------------------------------------
// MAIN APP
// --------------------------------------------------
function App() {
  // State declarations
  const [user, setUser] = useState<User | null>(null)
  const [isCheckingSession, setIsCheckingSession] = useState(true)

  // Restore existing authenticated session.
  useEffect(() => {
    let isMounted = true

    async function checkSession() {
      try {
        const savedUser = await restoreSession()

        if (isMounted) {
          setUser(savedUser)
        }
      } catch (error) {
        console.error('Could not restore session:', error)

        if (isMounted) {
          setUser(null)
        }
      } finally {
        if (isMounted) {
          setIsCheckingSession(false)
        }
      }
    }

    void checkSession()

    return () => {
      isMounted = false
    }
  }, [])


  // Logout.

  async function handleLogout() {
    try {
      await logout()
    } catch (error) {
      console.error('Logout failed:', error)
    } finally {
      setUser(null)
    }
  }

  // Session loading screen.

  if (isCheckingSession) {
    return (
      <div className="auth-loading">
        <h2>✳ TripCraft AI</h2>
        <p>Restoring your workspace...</p>
      </div>
    )
  }

  // Authentication screen.

  if (!user) {
    return <AuthScreen onLogin={setUser} />
  }

  // Authenticated dashboard.

  return <Dashboard user={user} onLogout={handleLogout} />
}

export default App
