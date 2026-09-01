import React, { useState, useEffect } from 'react'
import nsse_logo from "./assets/NSSE_logo.jpg";
import {
  LayoutDashboard,
  Users,
  Clock,
  HelpCircle,
  Video,
  FileBarChart,
  LogOut,
  Search,
  Plus,
  Trash2,
  X,
  Shield,
  RefreshCw,
  Filter,
  Download,
  AlertTriangle,
  Camera,
  UserCheck,
  Maximize2,
  Minimize2
} from 'lucide-react'

// Define Types
interface Person {
  person_id: string
  name: string
  person_type: string
  department: string | null
  is_active: boolean
  enrollment_date: string
  num_embeddings: number
  admission_number?: string | null
  gender?: string | null
  grade?: string | null
  class_name?: string | null
  section?: string | null
  academic_session?: string | null
  status?: string | null
  assigned_entrance_policy?: string | null
  employee_id?: string | null
  designation?: string | null
  shift?: string | null
  grace_period?: number | null
  joining_date?: string | null
}

interface EmbeddingInfo {
  id: number
  quality_score: number
  image_path: string
  created_at: string
}

interface PersonDetail extends Person {
  embeddings: EmbeddingInfo[]
}

interface AttendanceRecord {
  id: number
  person_id: string | null
  person_name: string
  person_type?: string
  department?: string
  camera_name: string
  first_entry_time: string
  is_confirmed: boolean
  notes: string | null
}

interface UnknownObservation {
  id: number
  camera_id: number
  camera_name: string
  observed_at: string
  snapshot_path: string | null
  confidence: number
  quality_score: number
}

interface CameraConfig {
  id: number
  camera_name: string
  rtsp_url: string
  location: string
  is_active: boolean
  is_online?: boolean
  created_at: string
}

interface SummaryCounts {
  total_students: number
  total_staff: number
  total_active: number
  present_today: number
  present_students: number
  present_staff: number
  absent_today: number
  unknown_today: number
  active_cameras: number
  inactive_cameras: number
}

interface WeeklyTrendItem {
  date: string
  day_name: string
  count: number
}

interface DashboardSummary {
  counts: SummaryCounts
  presence_rate: number
  weekly_trend: WeeklyTrendItem[]
}

export default function App() {
  const [token, setToken] = useState<string | null>(localStorage.getItem('admin_token'))
  const [username, setUsername] = useState<string | null>(localStorage.getItem('admin_username'))
  const [currentView, setCurrentView] = useState<string>('overview')

  // Login States
  const [loginUser, setLoginUser] = useState('')
  const [loginPass, setLoginPass] = useState('')
  const [loginError, setLoginError] = useState('')

  // Handle Log In
  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoginError('')
    try {
      const res = await fetch('/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: loginUser, password: loginPass })
      })
      if (!res.ok) {
        throw new Error('Invalid credentials')
      }
      const data = await res.json()
      if (data.token) {
        localStorage.setItem('admin_token', data.token)
        localStorage.setItem('admin_username', data.username)
        setToken(data.token)
        setUsername(data.username)
      }
    } catch (err: any) {
      setLoginError(err.message || 'Login failed')
    }
  }

  // Handle Log Out
  const handleLogout = () => {
    localStorage.removeItem('admin_token')
    localStorage.removeItem('admin_username')
    setToken(null)
    setUsername(null)
    setCurrentView('overview')
  }

  // Common Fetch Header
  const getAuthHeaders = () => ({
    'Authorization': `Bearer ${token}`
  })

  // Verify token on mount
  useEffect(() => {
    if (token) {
      fetch('/auth/verify', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ token })
      })
        .then(res => res.json())
        .then(data => {
          if (!data.success) {
            handleLogout()
          }
        })
        .catch(() => handleLogout())
    }
  }, [token])

  if (!token) {
    return (
      <div className="login-container">
        <div className="login-card">
          <div className="login-left">
            <div className="login-left-content">
              <div className="login-logo">
                <img src={nsse_logo} alt="NSSE Logo" />
              </div>
              <h1>NSSE</h1>
              <p>Haroonabad Campus</p>
              <div style={{ marginTop: '24px', fontSize: '13.5px', color: '#C9D2E0' }}>
                Face Recognition Attendance System Portal
              </div>
            </div>
            <div className="login-watermark">Knowledge, Discipline, Excellence</div>
          </div>
          <div className="login-right">
            <h2>Welcome Administrator</h2>
            <p>Sign in to configure settings and manage face data</p>

            <form onSubmit={handleLogin}>
              <div className="form-group">
                <label>Username</label>
                <input
                  type="text"
                  className="form-control"
                  placeholder="admin"
                  value={loginUser}
                  onChange={e => setLoginUser(e.target.value)}
                  required
                />
              </div>
              <div className="form-group">
                <label>Password</label>
                <input
                  type="password"
                  className="form-control"
                  placeholder="••••••••"
                  value={loginPass}
                  onChange={e => setLoginPass(e.target.value)}
                  required
                />
              </div>

              {loginError && (
                <div style={{ color: 'var(--bad)', marginBottom: '16px', fontWeight: 600 }}>
                  ✗ {loginError}
                </div>
              )}

              <button type="submit" className="btn btn-gold btn-full" style={{ marginTop: '8px' }}>
                <Shield size={16} /> Sign In securely
              </button>
            </form>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="app-container">
      {/* Sidebar Navigation */}
      <aside className="sidebar">
        <div className="sidebar-header">
          <div className="sidebar-logo">
            <img src={nsse_logo} alt="NSSE Logo" />
          </div>

          <div className="sidebar-title">
            <h2>NSSE Haroonabad</h2>
            <span>Attendance Panel</span>
          </div>
        </div>

        <nav className="sidebar-menu">
          <a
            className={`sidebar-item ${currentView === 'overview' ? 'active' : ''}`}
            onClick={() => setCurrentView('overview')}
          >
            <LayoutDashboard size={18} /> Overview
          </a>
          <a
            className={`sidebar-item ${currentView === 'people' ? 'active' : ''}`}
            onClick={() => setCurrentView('people')}
          >
            <Users size={18} /> People Management
          </a>
          <a
            className={`sidebar-item ${currentView === 'attendance' ? 'active' : ''}`}
            onClick={() => setCurrentView('attendance')}
          >
            <Clock size={18} /> Attendance Logs
          </a>
          <a
            className={`sidebar-item ${currentView === 'unknown' ? 'active' : ''}`}
            onClick={() => setCurrentView('unknown')}
          >
            <HelpCircle size={18} /> Unknown Faces
          </a>
          <a
            className={`sidebar-item ${currentView === 'cameras' ? 'active' : ''}`}
            onClick={() => setCurrentView('cameras')}
          >
            <Video size={18} /> Camera Config
          </a>
          <a
            className={`sidebar-item ${currentView === 'reports' ? 'active' : ''}`}
            onClick={() => setCurrentView('reports')}
          >
            <FileBarChart size={18} /> Export Reports
          </a>
        </nav>

        <div className="sidebar-footer">
          <div style={{ color: 'rgba(255,255,255,0.7)', fontWeight: 600 }}>Admin Session</div>
          <div>User: {username}</div>
          <button className="btn-logout" onClick={handleLogout}>
            <LogOut size={14} /> Log Out
          </button>
        </div>
      </aside>

      {/* Main Layout Area */}
      <main className="main-layout">
        <header className="topbar">
          <div className="topbar-title">
            <h1>
              {currentView === 'overview' && 'Dashboard Overview'}
              {currentView === 'people' && 'People & Face Registration'}
              {currentView === 'attendance' && 'Attendance Logs Search'}
              {currentView === 'unknown' && 'Unknown Biometric Review'}
              {currentView === 'cameras' && 'Network CCTV Streams'}
              {currentView === 'reports' && 'Custom Reports Center'}
            </h1>
          </div>
          <div className="topbar-user">
            <span className="user-badge">
              <Shield size={14} /> Administrator Account
            </span>
          </div>
        </header>

        <div className="content-container">
          {currentView === 'overview' && <OverviewView headers={getAuthHeaders()} />}
          {currentView === 'people' && <PeopleView headers={getAuthHeaders()} />}
          {currentView === 'attendance' && <AttendanceView headers={getAuthHeaders()} />}
          {currentView === 'unknown' && <UnknownReviewView headers={getAuthHeaders()} />}
          {currentView === 'cameras' && <CamerasView headers={getAuthHeaders()} />}
          {currentView === 'reports' && <ReportsView headers={getAuthHeaders()} />}
        </div>
      </main>
    </div>
  )
}

// ==========================================
// 1. OVERVIEW VIEW
// ==========================================
function OverviewView({ headers }: { headers: any }) {
  const [summary, setSummary] = useState<DashboardSummary | null>(null)
  const [recentRecords, setRecentRecords] = useState<AttendanceRecord[]>([])
  const [cameras, setCameras] = useState<CameraConfig[]>([])
  const [loading, setLoading] = useState(true)
  const [refreshKey, setRefreshKey] = useState(0)
  const [maximizedCamera, setMaximizedCamera] = useState<CameraConfig | null>(null)

  // Escape key handler to exit full screen
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setMaximizedCamera(null)
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [])

  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        const [sumRes, recRes, camRes] = await Promise.all([
          fetch('/reports/summary', { headers }),
          fetch('/attendance/today', { headers }),
          fetch('/cameras/list', { headers })
        ])

        if (sumRes.ok && recRes.ok && camRes.ok) {
          const sumData = await sumRes.json()
          const recData = await recRes.json()
          const camData = await camRes.json()
          setSummary(sumData)
          setRecentRecords(recData.slice(0, 15)) // display last 15 check-ins
          setCameras(camData)
        }
      } catch (err) {
        console.error('Error fetching dashboard summary stats', err)
      } finally {
        setLoading(false)
      }
    }

    fetchDashboardData()

    // Poll every 3 seconds for real-time live events updates
    const interval = setInterval(fetchDashboardData, 3000)
    return () => clearInterval(interval)
  }, [refreshKey])

  if (loading && !summary) {
    return <div style={{ padding: '40px', textAlign: 'center' }}>Loading dashboard analytics...</div>
  }

  const counts = summary?.counts || {
    total_students: 0,
    total_staff: 0,
    total_active: 0,
    present_today: 0,
    present_students: 0,
    present_staff: 0,
    absent_today: 0,
    unknown_today: 0,
    active_cameras: 0,
    inactive_cameras: 0
  }

  const currentMaxCamera = maximizedCamera ? cameras.find(c => c.id === maximizedCamera.id) || maximizedCamera : null

  return (
    <div>
      {/* KPI Stats Widgets */}
      <div className="kpi-row">
        <div className="kpi-card">
          <div className="kpi-details">
            <h3>Registered Students</h3>
            <div className="kpi-number">{counts.total_students}</div>
          </div>
          <div className="kpi-icon-wrapper blue">
            <Users size={22} />
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-details">
            <h3>Present Today</h3>
            <div className="kpi-number">
              {counts.present_today} <span style={{ fontSize: '12px', color: 'var(--good)' }}>({summary?.presence_rate}%)</span>
            </div>
          </div>
          <div className="kpi-icon-wrapper green">
            <UserCheck size={22} />
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-details">
            <h3>Unknown Detections</h3>
            <div className="kpi-number">{counts.unknown_today}</div>
          </div>
          <div className="kpi-icon-wrapper red">
            <AlertTriangle size={22} />
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-details">
            <h3>Active CCTV Streams</h3>
            <div className="kpi-number">{counts.active_cameras}</div>
          </div>
          <div className="kpi-icon-wrapper gold">
            <Video size={22} />
          </div>
        </div>
      </div>

      {/* Live Video Streams section */}
      <div className="card">
        <div className="card-header">
          <h2>Live Security Feed Feeds</h2>
          <button className="btn btn-sm btn-ghost" onClick={() => setRefreshKey(prev => prev + 1)}>
            <RefreshCw size={14} /> Refresh Video
          </button>
        </div>
        <div className="live-grid">
          {cameras.map(cam => (
            <div key={cam.id} className="camera-feed-card">
              {cam.is_active && cam.is_online ? (
                // In a production app, the source is /cameras/{id}/stream. 
                // To avoid loading caching issues, we append a timestamp.
                <img
                  src={`/cameras/${cam.id}/stream?t=${refreshKey}`}
                  alt={cam.camera_name}
                  onError={(e) => {
                    // Fallback to warning if stream not ready or offline
                    e.currentTarget.style.display = 'none'
                    const sibling = e.currentTarget.nextElementSibling as HTMLElement
                    if (sibling) sibling.style.display = 'flex'
                  }}
                />
              ) : null}
              
              <div className="camera-feed-offline" style={{ display: (cam.is_active && cam.is_online) ? 'none' : 'flex' }}>
                <Camera size={40} color="var(--ink-muted)" />
                <div style={{ fontWeight: 600 }}>
                  {!cam.is_active ? 'Stream Disabled / Offline' : 'Camera Offline'}
                </div>
                <div style={{ fontSize: '11px', color: 'rgba(255,255,255,0.4)' }}>
                  {!cam.is_active ? 'Activate stream in Camera Settings' : 'Check camera connection'}
                </div>
              </div>

              <div className="camera-feed-overlay">
                <span className="camera-feed-label">{cam.camera_name} — {cam.location}</span>
                <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                  <span className={`camera-feed-status ${cam.is_online ? 'badge-good' : 'badge-bad'}`}>
                    {cam.is_online ? 'Online' : 'Offline'}
                  </span>
                  {cam.is_active && (
                    <button
                      className="btn-camera-action"
                      style={{ pointerEvents: 'auto' }}
                      onClick={() => setMaximizedCamera(cam)}
                      title="Maximize Stream"
                    >
                      <Maximize2 size={12} />
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}

          {cameras.length === 0 && (
            <div style={{ gridColumn: '1 / -1', padding: '32px', textAlign: 'center', color: 'var(--ink-muted)' }}>
              No cameras configured yet. Go to Camera Config to add a stream.
            </div>
          )}
        </div>
      </div>

      {/* Live Feed Event check-ins & Weekly Trend */}
      <div className="grid-2col">
        {/* Scrollable Check-ins */}
        <div className="card" style={{ display: 'flex', flexDirection: 'column', height: '400px' }}>
          <div className="card-header" style={{ flexShrink: 0 }}>
            <h2>Today's Live Check-in Feed</h2>
            <span className="badge badge-neutral">{recentRecords.length} records</span>
          </div>
          <div style={{ overflowY: 'auto', flexGrow: 1, paddingRight: '8px' }}>
            <table className="table">
              <thead>
                <tr>
                  <th>Person</th>
                  <th>Camera</th>
                  <th>Time</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {recentRecords.map(rec => (
                  <tr key={rec.id}>
                    <td>
                      <div style={{ fontWeight: 600 }}>{rec.person_name}</div>
                      <div className="mono" style={{ fontSize: '11px', color: 'var(--crimson-700)' }}>
                        {rec.person_id || 'N/A'}
                      </div>
                    </td>
                    <td>{rec.camera_name}</td>
                    <td className="mono">{new Date(rec.first_entry_time).toLocaleTimeString()}</td>
                    <td>
                      <span className="badge badge-good">Present</span>
                    </td>
                  </tr>
                ))}

                {recentRecords.length === 0 && (
                  <tr>
                    <td colSpan={4} style={{ textAlign: 'center', padding: '32px', color: 'var(--ink-muted)' }}>
                      No entries recorded yet today.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Weekly Trend Visualizer */}
        <div className="card" style={{ height: '400px' }}>
          <div className="card-header">
            <h2>Weekly Attendance Trend</h2>
            <span className="badge badge-neutral">Last 7 Days</span>
          </div>
          <div style={{ display: 'flex', height: '240px', alignItems: 'flex-end', justifyContent: 'space-around', padding: '20px 0', borderBottom: '1px solid var(--line)' }}>
            {summary?.weekly_trend.map(item => {
              // Find max height for proportion
              const countsList = summary.weekly_trend.map(w => w.count)
              const maxCount = Math.max(...countsList, 1)
              const heightPct = (item.count / maxCount) * 180 + 10 // scale to max 180px
              return (
                <div key={item.date} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', width: '32px' }}>
                  <div style={{ fontSize: '11px', fontWeight: 600, marginBottom: '6px' }}>{item.count}</div>
                  <div
                    style={{
                      height: `${heightPct}px`,
                      width: '100%',
                      background: 'linear-gradient(180deg, var(--gold-500), var(--gold-600))',
                      borderRadius: '6px 6px 0 0',
                      transition: 'height 0.3s ease'
                    }}
                  />
                  <div style={{ fontSize: '11px', fontWeight: 600, color: 'var(--ink-muted)', marginTop: '8px' }}>
                    {item.day_name}
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </div>

      {maximizedCamera && currentMaxCamera && (
        <div className="maximized-stream-overlay" onClick={() => setMaximizedCamera(null)}>
          <div className="maximized-stream-container" onClick={(e) => e.stopPropagation()}>
            {currentMaxCamera.is_active && currentMaxCamera.is_online ? (
              <img
                src={`/cameras/${currentMaxCamera.id}/stream?t=${refreshKey}`}
                alt={currentMaxCamera.camera_name}
                onError={(e) => {
                  e.currentTarget.style.display = 'none'
                  const sibling = e.currentTarget.nextElementSibling as HTMLElement
                  if (sibling) {
                    (sibling as HTMLElement).style.display = 'flex'
                  }
                }}
              />
            ) : null}
            <div className="camera-feed-offline" style={{ display: (currentMaxCamera.is_active && currentMaxCamera.is_online) ? 'none' : 'flex' }}>
              <Camera size={64} color="var(--ink-muted)" />
              <div style={{ fontWeight: 600, fontSize: '18px' }}>
                {!currentMaxCamera.is_active ? 'Stream Disabled / Offline' : 'Camera Offline'}
              </div>
            </div>

            <div className="maximized-stream-header">
              <div className="maximized-stream-title">
                {currentMaxCamera.camera_name} — {currentMaxCamera.location}
              </div>
              <button className="maximized-stream-close" onClick={() => setMaximizedCamera(null)}>
                <Minimize2 size={14} /> Exit Fullscreen
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

// ==========================================
// 2. PEOPLE MANAGEMENT VIEW
// ==========================================

interface EnrollmentSlotDef {
  id: string
  label: string
  guide: string
  angle: string
  required: boolean
  icon: string
}

const ENROLLMENT_SLOTS: EnrollmentSlotDef[] = [
  {
    id: 'frontal',
    label: 'Frontal Neutral',
    guide: 'Looking directly at camera, neutral facial expression',
    angle: '0° Neutral',
    required: true,
    icon: '👤',
  },
  {
    id: 'left_turn',
    label: 'Slight Left Turn',
    guide: 'Head turned slightly left (~10°–15° angle)',
    angle: '~15° Left',
    required: true,
    icon: '👈',
  },
  {
    id: 'right_turn',
    label: 'Slight Right Turn',
    guide: 'Head turned slightly right (~10°–15° angle)',
    angle: '~15° Right',
    required: true,
    icon: '👉',
  },
  {
    id: 'chin_down',
    label: 'Slight Chin Down',
    guide: 'Head tilted slightly downward (~10° angle)',
    angle: '~10° Down',
    required: true,
    icon: '👇',
  },
  {
    id: 'chin_up',
    label: 'Slight Chin Up',
    guide: 'Head tilted slightly upward (~10° angle)',
    angle: '~10° Up',
    required: false,
    icon: '👆',
  },
  {
    id: 'expression',
    label: 'Natural Smile',
    guide: 'Natural smile or relaxed pleasant expression',
    angle: 'Smile / Open',
    required: false,
    icon: '😊',
  },
  {
    id: 'alternate',
    label: 'Alternate / Glasses',
    guide: 'With/without glasses or varied ambient lighting',
    angle: 'Alternate',
    required: false,
    icon: '👓',
  },
]

function PeopleView({ headers }: { headers: any }) {
  const [people, setPeople] = useState<Person[]>([])
  const [search, setSearch] = useState('')
  const [personTypeFilter, setPersonTypeFilter] = useState('')
  const [loading, setLoading] = useState(true)
  
  // Modals
  const [showAddModal, setShowAddModal] = useState(false)
  const [showDetailModal, setShowDetailModal] = useState(false)
  const [personDetail, setPersonDetail] = useState<PersonDetail | null>(null)
  const [formId, setFormId] = useState('')
  const [formName, setFormName] = useState('')
  const [formType, setFormType] = useState('student')
  const [formDept, setFormDept] = useState('')
  const [formError, setFormError] = useState('')
  const [formSuccess, setFormSuccess] = useState('')
  const [submitLoading, setSubmitLoading] = useState(false)

  // Multi-Photo Enrollment Slots State
  const [slotFiles, setSlotFiles] = useState<{ [key: string]: File | null }>({
    frontal: null,
    left_turn: null,
    right_turn: null,
    chin_down: null,
    chin_up: null,
    expression: null,
    alternate: null,
  })
  const [slotPreviews, setSlotPreviews] = useState<{ [key: string]: string | null }>({
    frontal: null,
    left_turn: null,
    right_turn: null,
    chin_down: null,
    chin_up: null,
    expression: null,
    alternate: null,
  })

  // Student specific form inputs
  const [formAdmissionNum, setFormAdmissionNum] = useState('')
  const [formGender, setFormGender] = useState('')
  const [formGrade, setFormGrade] = useState('')
  const [formClass, setFormClass] = useState('')
  const [formSection, setFormSection] = useState('')
  const [formAcademicSession, setFormAcademicSession] = useState('')
  const [formStatus, setFormStatus] = useState('active')
  const [formAssignedEntrancePolicy, setFormAssignedEntrancePolicy] = useState('')

  // Employee specific form inputs
  const [formEmployeeId, setFormEmployeeId] = useState('')
  const [formDesignation, setFormDesignation] = useState('')
  const [formShift, setFormShift] = useState('')
  const [formGracePeriod, setFormGracePeriod] = useState('')
  const [formJoiningDate, setFormJoiningDate] = useState('')

  // Edit State variables
  const [isEditing, setIsEditing] = useState(false)
  const [editName, setEditName] = useState('')
  const [editDept, setEditDept] = useState('')
  const [editAdmissionNum, setEditAdmissionNum] = useState('')
  const [editGender, setEditGender] = useState('')
  const [editGrade, setEditGrade] = useState('')
  const [editClass, setEditClass] = useState('')
  const [editSection, setEditSection] = useState('')
  const [editAcademicSession, setEditAcademicSession] = useState('')
  const [editStatus, setEditStatus] = useState('')
  const [editAssignedEntrancePolicy, setEditAssignedEntrancePolicy] = useState('')
  const [editEmployeeId, setEditEmployeeId] = useState('')
  const [editDesignation, setEditDesignation] = useState('')
  const [editShift, setEditShift] = useState('')
  const [editGracePeriod, setEditGracePeriod] = useState('')
  const [editJoiningDate, setEditJoiningDate] = useState('')
  const [editError, setEditError] = useState('')

  const handleSlotFileChange = (slotId: string, file: File | null) => {
    setSlotFiles(prev => ({ ...prev, [slotId]: file }))
    if (file) {
      const url = URL.createObjectURL(file)
      setSlotPreviews(prev => {
        if (prev[slotId]) URL.revokeObjectURL(prev[slotId]!)
        return { ...prev, [slotId]: url }
      })
    } else {
      setSlotPreviews(prev => {
        if (prev[slotId]) URL.revokeObjectURL(prev[slotId]!)
        return { ...prev, [slotId]: null }
      })
    }
  }

  const resetEnrollmentForm = () => {
    setFormId('')
    setFormName('')
    setFormDept('')
    setSlotFiles({
      frontal: null,
      left_turn: null,
      right_turn: null,
      chin_down: null,
      chin_up: null,
      expression: null,
      alternate: null,
    })
    Object.values(slotPreviews).forEach(url => {
      if (url) URL.revokeObjectURL(url)
    })
    setSlotPreviews({
      frontal: null,
      left_turn: null,
      right_turn: null,
      chin_down: null,
      chin_up: null,
      expression: null,
      alternate: null,
    })
    setFormAdmissionNum('')
    setFormGender('')
    setFormGrade('')
    setFormClass('')
    setFormSection('')
    setFormAcademicSession('')
    setFormStatus('active')
    setFormAssignedEntrancePolicy('')
    setFormEmployeeId('')
    setFormDesignation('')
    setFormShift('')
    setFormGracePeriod('')
    setFormJoiningDate('')
    setFormError('')
    setFormSuccess('')
  }

  const fetchPeople = async () => {
    try {
      const res = await fetch('/people/list?active_only=false', { headers })
      const data = await res.json()
      if (res.ok) {
        setPeople(data)
      }
    } catch (err) {
      console.error('Error fetching people list', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchPeople()
  }, [])

  // Open details modal
  const handleOpenDetail = async (personId: string) => {
    try {
      setIsEditing(false)
      setEditError('')
      const res = await fetch(`/people/detail/${personId}`, { headers })
      const data = await res.json()
      if (res.ok) {
        setPersonDetail(data)
        setEditName(data.name || '')
        setEditDept(data.department || '')
        setEditAdmissionNum(data.admission_number || '')
        setEditGender(data.gender || '')
        setEditGrade(data.grade || '')
        setEditClass(data.class_name || '')
        setEditSection(data.section || '')
        setEditAcademicSession(data.academic_session || '')
        setEditStatus(data.status || 'active')
        setEditAssignedEntrancePolicy(data.assigned_entrance_policy || '')
        setEditEmployeeId(data.employee_id || '')
        setEditDesignation(data.designation || '')
        setEditShift(data.shift || '')
        setEditGracePeriod(data.grace_period !== null && data.grace_period !== undefined ? String(data.grace_period) : '')
        setEditJoiningDate(data.joining_date ? data.joining_date.split('T')[0] : '')
        setShowDetailModal(true)
      }
    } catch (err) {
      console.error('Error fetching person details', err)
    }
  }

  // Toggle active status
  const handleToggleStatus = async (personId: string, currentStatus: boolean) => {
    try {
      const res = await fetch(`/people/toggle/${personId}?active=${!currentStatus}`, {
        method: 'PUT',
        headers
      })
      if (res.ok) {
        setPeople(prev =>
          prev.map(p =>
            p.person_id === personId ? { ...p, is_active: !currentStatus } : p
          )
        )
      }
    } catch (err) {
      console.error('Failed to toggle status', err)
    }
  }

  // Delete person record
  const handleDeletePerson = async (personId: string) => {
    if (!window.confirm(`Are you sure you want to delete person '${personId}' and all associated biometric embeddings?`)) {
      return
    }
    try {
      const res = await fetch(`/people/delete/${personId}`, {
        method: 'DELETE',
        headers
      })
      if (res.ok) {
        setPeople(prev => prev.filter(p => p.person_id !== personId))
        setShowDetailModal(false)
      }
    } catch (err) {
      console.error('Failed to delete person', err)
    }
  }

  const totalSelectedPhotos = Object.values(slotFiles).filter(Boolean).length

  // Handle Enrollment submit
  const handleEnrollSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setFormError('')
    setFormSuccess('')

    if (totalSelectedPhotos < 4) {
      setFormError(`Please attach at least 4 face photos (currently attached: ${totalSelectedPhotos}/4 required).`)
      return
    }
    if (totalSelectedPhotos > 7) {
      setFormError(`Maximum 7 photos allowed (currently attached: ${totalSelectedPhotos}).`)
      return
    }

    setSubmitLoading(true)
    const formData = new FormData()
    formData.append('person_id', formId)
    formData.append('name', formName)
    formData.append('person_type', formType)
    
    if (formType === 'student') {
      formData.append('admission_number', formAdmissionNum || formId)
      formData.append('gender', formGender)
      formData.append('grade', formGrade)
      formData.append('class_name', formClass)
      formData.append('section', formSection)
      formData.append('academic_session', formAcademicSession)
      formData.append('status', formStatus)
      formData.append('assigned_entrance_policy', formAssignedEntrancePolicy)
    } else {
      formData.append('employee_id', formEmployeeId || formId)
      formData.append('department', formDept)
      formData.append('designation', formDesignation)
      formData.append('shift', formShift)
      if (formGracePeriod) formData.append('grace_period', formGracePeriod)
      if (formJoiningDate) formData.append('joining_date', formJoiningDate)
    }
    
    const labels: string[] = []
    ENROLLMENT_SLOTS.forEach(slot => {
      const file = slotFiles[slot.id]
      if (file) {
        formData.append('images', file)
        labels.push(slot.label)
      }
    })
    formData.append('labels', JSON.stringify(labels))

    try {
      const res = await fetch('/people/enroll', {
        method: 'POST',
        headers: {
          'Authorization': headers['Authorization']
        },
        body: formData
      })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || 'Enrollment failed')
      }
      setFormSuccess(data.message || 'Person successfully enrolled with multi-photo embeddings!')
      resetEnrollmentForm()
      
      // Refresh list
      fetchPeople()
    } catch (err: any) {
      setFormError(err.message || 'Face detection or image quality check failed. Ensure the photos are clear and unblurred.')
    } finally {
      setSubmitLoading(false)
    }
  }

  // Handle Edit Submit
  const handleEditSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!personDetail) return
    setEditError('')
    try {
      const body = {
        name: editName,
        person_type: personDetail.person_type,
        department: personDetail.person_type !== 'student' ? editDept : null,
        // Student fields
        admission_number: editAdmissionNum || null,
        gender: editGender || null,
        grade: editGrade || null,
        class_name: editClass || null,
        section: editSection || null,
        academic_session: editAcademicSession || null,
        status: editStatus || null,
        assigned_entrance_policy: editAssignedEntrancePolicy || null,
        // Employee fields
        employee_id: editEmployeeId || null,
        designation: editDesignation || null,
        shift: editShift || null,
        grace_period: editGracePeriod ? parseInt(editGracePeriod) : null,
        joining_date: editJoiningDate || null,
      }

      const res = await fetch(`/people/update/${personDetail.person_id}`, {
        method: 'PUT',
        headers: {
          ...headers,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(body)
      })

      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || 'Failed to update person details')
      }

      setPersonDetail((prev: PersonDetail | null) => prev ? { ...prev, ...data } : null)
      fetchPeople()
      setIsEditing(false)
    } catch (err: any) {
      setEditError(err.message || 'Error updating details')
    }
  }

  // Filter list
  const filteredPeople = people.filter(p => {
    const matchesSearch =
      p.name.toLowerCase().includes(search.toLowerCase()) ||
      p.person_id.toLowerCase().includes(search.toLowerCase())
    const matchesType = personTypeFilter ? p.person_type === personTypeFilter : true
    return matchesSearch && matchesType
  })

  return (
    <div>
      <div className="card">
        {/* Search and Filters row */}
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '14px', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', gap: '10px', flexGrow: 1, maxWidth: '500px' }}>
            <div className="form-group" style={{ marginBottom: 0, flexGrow: 1, position: 'relative' }}>
              <input
                type="text"
                className="form-control"
                style={{ paddingLeft: '36px' }}
                placeholder="Search by student name or roll number/ID..."
                value={search}
                onChange={e => setSearch(e.target.value)}
              />
              <Search size={16} color="var(--ink-muted)" style={{ position: 'absolute', left: '12px', top: '12px' }} />
            </div>
            <select
              className="form-control"
              style={{ width: '150px' }}
              value={personTypeFilter}
              onChange={e => setPersonTypeFilter(e.target.value)}
            >
              <option value="">All Roles</option>
              <option value="student">Students</option>
              <option value="teacher">Teachers</option>
              <option value="staff">Staff Members</option>
            </select>
          </div>

          <button className="btn btn-crimson" onClick={() => { resetEnrollmentForm(); setShowAddModal(true); }}>
            <Plus size={16} /> Enroll New Person
          </button>
        </div>
      </div>

      {/* Grid of registered persons */}
      <div className="card">
        <div className="table-responsive">
          <table className="table">
            <thead>
              <tr>
                <th>Person Name</th>
                <th>Roll / ID</th>
                <th>Category</th>
                <th>Academic / Dept</th>
                <th>Embeddings</th>
                <th>Registered Date</th>
                <th>Status</th>
                <th style={{ textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredPeople.map(p => (
                <tr key={p.person_id}>
                  <td>
                    <div style={{ fontWeight: 600 }}>{p.name}</div>
                  </td>
                  <td>
                    <span className="mono">{p.person_id}</span>
                  </td>
                  <td>
                    <span className="badge badge-info" style={{ textTransform: 'capitalize' }}>
                      {p.person_type}
                    </span>
                  </td>
                  <td>
                    {p.person_type === 'student' ? (
                      <span>{p.class_name ? `${p.class_name} (${p.section || 'All'})` : 'Student'}</span>
                    ) : (
                      <span>{p.department || 'General'}</span>
                    )}
                  </td>
                  <td>
                    <span className="badge badge-info" style={{ fontWeight: 600 }}>
                      {p.num_embeddings || 0} vectors
                    </span>
                  </td>
                  <td style={{ color: 'var(--ink-muted)' }}>
                    {new Date(p.enrollment_date).toLocaleDateString()}
                  </td>
                  <td>
                    <span className={`badge ${p.is_active ? 'badge-success' : 'badge-danger'}`}>
                      {p.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                  <td style={{ textAlign: 'right' }}>
                    <div style={{ display: 'inline-flex', gap: '6px' }}>
                      <button
                        className="btn btn-ghost btn-sm"
                        onClick={() => handleOpenDetail(p.person_id)}
                      >
                        View Dossier
                      </button>
                      <button
                        className={`btn btn-sm ${p.is_active ? 'btn-ghost' : 'btn-outline'}`}
                        style={{ color: p.is_active ? 'var(--warn)' : 'var(--good)' }}
                        onClick={() => handleToggleStatus(p.person_id, p.is_active)}
                      >
                        {p.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}

              {filteredPeople.length === 0 && (
                <tr>
                  <td colSpan={8} style={{ textAlign: 'center', padding: '32px', color: 'var(--ink-muted)' }}>
                    {loading ? 'Fetching person records...' : 'No enrolled people found.'}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* MODAL 1: ADD / ENROLL PERSON */}
      {showAddModal && (
        <div className="modal-overlay">
          <div className="modal-box" style={{ maxWidth: '860px', width: '92vw' }}>
            <div className="modal-header">
              <div>
                <h2>Enroll Student/Staff Member</h2>
                <div style={{ fontSize: '12px', color: 'var(--ink-muted)', marginTop: '2px' }}>
                  Multi-photo guided biometric enrollment (Minimum 4, Maximum 7 photos)
                </div>
              </div>
              <button className="btn-close" onClick={() => { setShowAddModal(false); resetEnrollmentForm(); }}>
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleEnrollSubmit}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
                <div className="form-group">
                  <label>Roll Number / Unique ID *</label>
                  <input
                    type="text"
                    className="form-control"
                    placeholder="e.g. STU102"
                    value={formId}
                    onChange={e => setFormId(e.target.value)}
                    required
                  />
                </div>

                <div className="form-group">
                  <label>Full Name *</label>
                  <input
                    type="text"
                    className="form-control"
                    placeholder="e.g. Muhammad Ali"
                    value={formName}
                    onChange={e => setFormName(e.target.value)}
                    required
                  />
                </div>

                <div className="form-group">
                  <label>Category *</label>
                  <select className="form-control" value={formType} onChange={e => setFormType(e.target.value)}>
                    <option value="student">Student</option>
                    <option value="teacher">Teacher</option>
                    <option value="staff">Staff</option>
                  </select>
                </div>

                {formType === 'student' ? (
                  <>
                    <div className="form-group">
                      <label>Admission Number</label>
                      <input
                        type="text"
                        className="form-control"
                        placeholder="e.g. ADM2026-004"
                        value={formAdmissionNum}
                        onChange={e => setFormAdmissionNum(e.target.value)}
                      />
                    </div>
                    <div className="form-group">
                      <label>Gender</label>
                      <select className="form-control" value={formGender} onChange={e => setFormGender(e.target.value)}>
                        <option value="">Select Gender</option>
                        <option value="Male">Male</option>
                        <option value="Female">Female</option>
                        <option value="Other">Other</option>
                      </select>
                    </div>
                    <div className="form-group">
                      <label>Grade</label>
                      <input
                        type="text"
                        className="form-control"
                        placeholder="e.g. Grade 11"
                        value={formGrade}
                        onChange={e => setFormGrade(e.target.value)}
                      />
                    </div>
                    <div className="form-group">
                      <label>Class</label>
                      <input
                        type="text"
                        className="form-control"
                        placeholder="e.g. ICS-A"
                        value={formClass}
                        onChange={e => setFormClass(e.target.value)}
                      />
                    </div>
                    <div className="form-group">
                      <label>Section</label>
                      <input
                        type="text"
                        className="form-control"
                        placeholder="e.g. Blue"
                        value={formSection}
                        onChange={e => setFormSection(e.target.value)}
                      />
                    </div>
                    <div className="form-group">
                      <label>Academic Session</label>
                      <input
                        type="text"
                        className="form-control"
                        placeholder="e.g. 2026-27"
                        value={formAcademicSession}
                        onChange={e => setFormAcademicSession(e.target.value)}
                      />
                    </div>
                    <div className="form-group">
                      <label>Status</label>
                      <select className="form-control" value={formStatus} onChange={e => setFormStatus(e.target.value)}>
                        <option value="active">Active</option>
                        <option value="inactive">Inactive</option>
                        <option value="on_leave">On Leave</option>
                      </select>
                    </div>
                    <div className="form-group" style={{ gridColumn: '1 / -1' }}>
                      <label>Assigned Entrance Policy</label>
                      <input
                        type="text"
                        className="form-control"
                        placeholder="e.g. MainGateAccessOnly"
                        value={formAssignedEntrancePolicy}
                        onChange={e => setFormAssignedEntrancePolicy(e.target.value)}
                      />
                    </div>
                  </>
                ) : (
                  <>
                    <div className="form-group">
                      <label>Employee ID</label>
                      <input
                        type="text"
                        className="form-control"
                        placeholder="e.g. EMP302"
                        value={formEmployeeId}
                        onChange={e => setFormEmployeeId(e.target.value)}
                      />
                    </div>
                    <div className="form-group">
                      <label>Department</label>
                      <input
                        type="text"
                        className="form-control"
                        placeholder="e.g. Computer Science"
                        value={formDept}
                        onChange={e => setFormDept(e.target.value)}
                      />
                    </div>
                    <div className="form-group">
                      <label>Designation</label>
                      <input
                        type="text"
                        className="form-control"
                        placeholder="e.g. Assistant Professor"
                        value={formDesignation}
                        onChange={e => setFormDesignation(e.target.value)}
                      />
                    </div>
                    <div className="form-group">
                      <label>Shift</label>
                      <select className="form-control" value={formShift} onChange={e => setFormShift(e.target.value)}>
                        <option value="">Select Shift</option>
                        <option value="Morning">Morning</option>
                        <option value="Evening">Evening</option>
                        <option value="Night">Night</option>
                      </select>
                    </div>
                    <div className="form-group">
                      <label>Grace Period (minutes)</label>
                      <input
                        type="number"
                        className="form-control"
                        placeholder="e.g. 15"
                        value={formGracePeriod}
                        onChange={e => setFormGracePeriod(e.target.value)}
                      />
                    </div>
                    <div className="form-group">
                      <label>Joining Date</label>
                      <input
                        type="date"
                        className="form-control"
                        value={formJoiningDate}
                        onChange={e => setFormJoiningDate(e.target.value)}
                      />
                    </div>
                  </>
                )}
              </div>

              {/* MULTI-PHOTO BIOMETRIC ENROLLMENT SLOTS */}
              <div className="enroll-section-header">
                <div>
                  <h3 style={{ fontSize: '14px', fontWeight: 700, margin: 0, color: 'var(--ink-900)' }}>
                    Biometric Face Capture Slots (Min 4, Max 7)
                  </h3>
                  <span style={{ fontSize: '11.5px', color: 'var(--ink-muted)' }}>
                    Attach high-resolution photos matching each guided head angle to maximize recognition accuracy.
                  </span>
                </div>
                <div className={`enroll-counter-badge ${totalSelectedPhotos >= 4 ? 'ready' : 'pending'}`}>
                  {totalSelectedPhotos >= 4 ? `✓ Ready (${totalSelectedPhotos}/7 attached)` : `⚠ ${totalSelectedPhotos} / 4 minimum attached`}
                </div>
              </div>

              <div className="enroll-slots-grid">
                {ENROLLMENT_SLOTS.map((slot, index) => {
                  const file = slotFiles[slot.id]
                  const preview = slotPreviews[slot.id]
                  const fileInputId = `slot-input-${slot.id}`

                  return (
                    <div
                      key={slot.id}
                      className={`enroll-slot-card ${file ? 'has-file' : ''}`}
                      onClick={() => {
                        if (!file) {
                          document.getElementById(fileInputId)?.click()
                        }
                      }}
                    >
                      <div className="enroll-slot-header">
                        <span className="enroll-slot-title">
                          <span>{slot.icon}</span> {index + 1}. {slot.label}
                        </span>
                        <span className={`enroll-slot-badge ${slot.required ? 'required' : 'optional'}`}>
                          {slot.required ? 'Required' : 'Optional'}
                        </span>
                      </div>

                      <div className="enroll-slot-guide">
                        {slot.guide}
                      </div>

                      <div className="enroll-slot-preview-box">
                        {preview ? (
                          <>
                            <img src={preview} alt={slot.label} className="enroll-slot-preview-img" />
                            <button
                              type="button"
                              className="enroll-slot-remove-btn"
                              title="Remove photo"
                              onClick={(e) => {
                                e.stopPropagation()
                                handleSlotFileChange(slot.id, null)
                                const input = document.getElementById(fileInputId) as HTMLInputElement
                                if (input) input.value = ''
                              }}
                            >
                              <X size={13} />
                            </button>
                          </>
                        ) : (
                          <div className="enroll-slot-empty">
                            <Camera size={22} color="var(--ink-muted)" />
                            <span>Click to attach</span>
                            <span style={{ fontSize: '9.5px', opacity: 0.75 }}>{slot.angle}</span>
                          </div>
                        )}
                      </div>

                      <input
                        id={fileInputId}
                        type="file"
                        accept="image/jpeg,image/png,image/webp"
                        style={{ display: 'none' }}
                        onChange={(e) => {
                          const f = e.target.files?.[0] || null
                          handleSlotFileChange(slot.id, f)
                        }}
                      />

                      <div style={{ marginTop: '8px', fontSize: '10.5px', textAlign: 'center', fontWeight: 600, color: file ? 'var(--good)' : 'var(--ink-muted)' }}>
                        {file ? '✓ Photo Attached' : (slot.required ? '• Required Slot' : '• Optional Slot')}
                      </div>
                    </div>
                  )
                })}
              </div>

              {formError && (
                <div style={{ color: 'var(--bad)', margin: '12px 0', fontSize: '12px', fontWeight: 600, whiteSpace: 'pre-line' }}>
                  ✗ {formError}
                </div>
              )}

              {formSuccess && (
                <div style={{ color: 'var(--good)', margin: '12px 0', fontSize: '12px', fontWeight: 600, whiteSpace: 'pre-line' }}>
                  ✓ {formSuccess}
                </div>
              )}

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '20px' }}>
                <button
                  type="button"
                  className="btn btn-ghost"
                  onClick={() => { setShowAddModal(false); resetEnrollmentForm(); }}
                  disabled={submitLoading}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="btn btn-crimson"
                  disabled={submitLoading || totalSelectedPhotos < 4}
                >
                  {submitLoading ? 'Registering & Assessing...' : `Enroll & Index (${totalSelectedPhotos} Photos)`}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL 2: PERSON DETAILS & EMBEDDINGS */}
      {showDetailModal && (
        <div className="modal-overlay">
          <div className="modal-box" style={{ maxWidth: '640px' }}>
            <div className="modal-header">
              <h2>Student/Employee Dossier</h2>
              <button className="btn-close" onClick={() => setShowDetailModal(false)}>
                <X size={20} />
              </button>
            </div>

            {personDetail ? (
              <div>
                {isEditing ? (
                  <form onSubmit={handleEditSubmit}>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px', marginBottom: '20px' }}>
                      <div className="form-group">
                        <label>Full Name *</label>
                        <input
                          type="text"
                          className="form-control"
                          value={editName}
                          onChange={e => setEditName(e.target.value)}
                          required
                        />
                      </div>
                      
                      {personDetail.person_type === 'student' ? (
                        <>
                          <div className="form-group">
                            <label>Admission Number</label>
                            <input
                              type="text"
                              className="form-control"
                              value={editAdmissionNum}
                              onChange={e => setEditAdmissionNum(e.target.value)}
                            />
                          </div>
                          <div className="form-group">
                            <label>Gender</label>
                            <select className="form-control" value={editGender} onChange={e => setEditGender(e.target.value)}>
                              <option value="">Select Gender</option>
                              <option value="Male">Male</option>
                              <option value="Female">Female</option>
                              <option value="Other">Other</option>
                            </select>
                          </div>
                          <div className="form-group">
                            <label>Grade</label>
                            <input
                              type="text"
                              className="form-control"
                              value={editGrade}
                              onChange={e => setEditGrade(e.target.value)}
                            />
                          </div>
                          <div className="form-group">
                            <label>Class</label>
                            <input
                              type="text"
                              className="form-control"
                              value={editClass}
                              onChange={e => setEditClass(e.target.value)}
                            />
                          </div>
                          <div className="form-group">
                            <label>Section</label>
                            <input
                              type="text"
                              className="form-control"
                              value={editSection}
                              onChange={e => setEditSection(e.target.value)}
                            />
                          </div>
                          <div className="form-group">
                            <label>Academic Session</label>
                            <input
                              type="text"
                              className="form-control"
                              value={editAcademicSession}
                              onChange={e => setEditAcademicSession(e.target.value)}
                            />
                          </div>
                          <div className="form-group">
                            <label>Status</label>
                            <select className="form-control" value={editStatus} onChange={e => setEditStatus(e.target.value)}>
                              <option value="active">Active</option>
                              <option value="inactive">Inactive</option>
                              <option value="on_leave">On Leave</option>
                            </select>
                          </div>
                          <div className="form-group" style={{ gridColumn: '1 / -1' }}>
                            <label>Assigned Entrance Policy</label>
                            <input
                              type="text"
                              className="form-control"
                              value={editAssignedEntrancePolicy}
                              onChange={e => setEditAssignedEntrancePolicy(e.target.value)}
                            />
                          </div>
                        </>
                      ) : (
                        <>
                          <div className="form-group">
                            <label>Employee ID</label>
                            <input
                              type="text"
                              className="form-control"
                              value={editEmployeeId}
                              onChange={e => setEditEmployeeId(e.target.value)}
                            />
                          </div>
                          <div className="form-group">
                            <label>Department</label>
                            <input
                              type="text"
                              className="form-control"
                              value={editDept}
                              onChange={e => setEditDept(e.target.value)}
                            />
                          </div>
                          <div className="form-group">
                            <label>Designation</label>
                            <input
                              type="text"
                              className="form-control"
                              value={editDesignation}
                              onChange={e => setEditDesignation(e.target.value)}
                            />
                          </div>
                          <div className="form-group">
                            <label>Shift</label>
                            <select className="form-control" value={editShift} onChange={e => setEditShift(e.target.value)}>
                              <option value="">Select Shift</option>
                              <option value="Morning">Morning</option>
                              <option value="Evening">Evening</option>
                              <option value="Night">Night</option>
                            </select>
                          </div>
                          <div className="form-group">
                            <label>Grace Period (minutes)</label>
                            <input
                              type="number"
                              className="form-control"
                              value={editGracePeriod}
                              onChange={e => setEditGracePeriod(e.target.value)}
                            />
                          </div>
                          <div className="form-group">
                            <label>Joining Date</label>
                            <input
                              type="date"
                              className="form-control"
                              value={editJoiningDate}
                              onChange={e => setEditJoiningDate(e.target.value)}
                            />
                          </div>
                        </>
                      )}
                    </div>

                    {editError && (
                      <div style={{ color: 'var(--bad)', margin: '12px 0', fontSize: '12px', fontWeight: 600 }}>
                        ✗ {editError}
                      </div>
                    )}

                    <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', borderTop: '1px solid var(--line)', paddingTop: '16px' }}>
                      <button type="button" className="btn btn-ghost btn-sm" onClick={() => setIsEditing(false)}>
                        Cancel
                      </button>
                      <button type="submit" className="btn btn-crimson btn-sm">
                        Save Changes
                      </button>
                    </div>
                  </form>
                ) : (
                  <div>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px', marginBottom: '20px' }}>
                      <div>
                        <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Name</label>
                        <div style={{ fontSize: '16px', fontWeight: 700, color: 'var(--ink-900)' }}>{personDetail.name}</div>
                      </div>
                      <div>
                        <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Roll No / ID</label>
                        <div className="mono" style={{ fontSize: '15px', fontWeight: 600 }}>{personDetail.person_id}</div>
                      </div>
                      <div>
                        <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Category</label>
                        <div style={{ textTransform: 'capitalize', fontWeight: 600 }}>{personDetail.person_type}</div>
                      </div>

                      {personDetail.person_type === 'student' ? (
                        <>
                          <div>
                            <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Admission Number</label>
                            <div>{personDetail.admission_number || 'N/A'}</div>
                          </div>
                          <div>
                            <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Gender</label>
                            <div>{personDetail.gender || 'N/A'}</div>
                          </div>
                          <div>
                            <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Grade</label>
                            <div>{personDetail.grade || 'N/A'}</div>
                          </div>
                          <div>
                            <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Class</label>
                            <div>{personDetail.class_name || 'N/A'}</div>
                          </div>
                          <div>
                            <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Section</label>
                            <div>{personDetail.section || 'N/A'}</div>
                          </div>
                          <div>
                            <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Academic Session</label>
                            <div>{personDetail.academic_session || 'N/A'}</div>
                          </div>
                          <div>
                            <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Status</label>
                            <div style={{ textTransform: 'capitalize' }}>{personDetail.status || 'Active'}</div>
                          </div>
                          <div style={{ gridColumn: '1 / -1' }}>
                            <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Assigned Entrance Policy</label>
                            <div>{personDetail.assigned_entrance_policy || 'N/A'}</div>
                          </div>
                        </>
                      ) : (
                        <>
                          <div>
                            <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Employee ID</label>
                            <div>{personDetail.employee_id || 'N/A'}</div>
                          </div>
                          <div>
                            <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Department</label>
                            <div>{personDetail.department || 'N/A'}</div>
                          </div>
                          <div>
                            <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Designation</label>
                            <div>{personDetail.designation || 'N/A'}</div>
                          </div>
                          <div>
                            <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Shift</label>
                            <div>{personDetail.shift || 'N/A'}</div>
                          </div>
                          <div>
                            <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Grace Period</label>
                            <div>{personDetail.grace_period != null ? `${personDetail.grace_period} mins` : 'N/A'}</div>
                          </div>
                          <div>
                            <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Joining Date</label>
                            <div>{personDetail.joining_date ? new Date(personDetail.joining_date).toLocaleDateString() : 'N/A'}</div>
                          </div>
                        </>
                      )}
                    </div>

                    <div style={{ borderTop: '1px solid var(--line)', paddingTop: '16px', marginBottom: '20px' }}>
                      <h3 style={{ fontSize: '13px', marginBottom: '10px' }}>Enrolled Biometric Photos</h3>
                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px' }}>
                        {personDetail.embeddings.map((emb) => (
                          <div key={emb.id} style={{ border: '1px solid var(--line)', borderRadius: '8px', overflow: 'hidden', backgroundColor: 'var(--surface-alt)' }}>
                            <div style={{ width: '100%', aspectRatio: '1', overflow: 'hidden' }}>
                              <img
                                src={`/storage/enrollment/${personDetail.person_id}/${emb.image_path.split(pathSeparator()).pop()}`}
                                alt="Enrollment face"
                                style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                                onError={(e) => {
                                  const parts = emb.image_path.replace(/\\/g, '/').split('/storage/');
                                  if (parts.length > 1) {
                                    e.currentTarget.src = `/storage/${parts[1]}`;
                                  }
                                }}
                              />
                            </div>
                            <div style={{ padding: '4px', fontSize: '10px', textAlign: 'center', color: 'var(--ink-muted)', fontWeight: 600 }}>
                              Quality: {emb.quality_score.toFixed(2)}
                            </div>
                          </div>
                        ))}

                        {personDetail.embeddings.length === 0 && (
                          <div style={{ gridColumn: '1 / -1', padding: '16px', textAlign: 'center', color: 'var(--ink-muted)' }}>
                            No indexed photos found for this person.
                          </div>
                        )}
                      </div>
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', borderTop: '1px solid var(--line)', paddingTop: '16px' }}>
                      <div style={{ display: 'flex', gap: '8px' }}>
                        <button className="btn btn-danger btn-sm" onClick={() => handleDeletePerson(personDetail.person_id)}>
                          <Trash2 size={12} /> Delete enrollment files
                        </button>
                        <button className="btn btn-outline btn-sm" onClick={() => setIsEditing(true)}>
                          Edit Details
                        </button>
                      </div>
                      <button className="btn btn-ghost btn-sm" onClick={() => setShowDetailModal(false)}>
                        Close
                      </button>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div style={{ padding: '24px', textAlign: 'center' }}>Loading dossier details...</div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

// Simple separator logic helper
function pathSeparator() {
  return navigator.userAgent.includes('Windows') ? '\\' : '/'
}

// ==========================================
// 3. ATTENDANCE LOGS VIEW
// ==========================================
function AttendanceView({ headers }: { headers: any }) {
  const [records, setRecords] = useState<AttendanceRecord[]>([])
  const [cameras, setCameras] = useState<CameraConfig[]>([])
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [personType, setPersonType] = useState('')
  const [cameraId, setCameraId] = useState('')
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)

  const fetchHistory = async () => {
    setLoading(true)
    try {
      const params = new URLSearchParams()
      if (startDate) params.append('start_date', startDate)
      if (endDate) params.append('end_date', endDate)
      if (personType) params.append('person_type', personType)
      if (cameraId) params.append('camera_id', cameraId)
      if (search) params.append('search', search)

      const res = await fetch(`/attendance/history?${params.toString()}`, { headers })
      if (res.ok) {
        const data = await res.json()
        setRecords(data)
      }
    } catch (err) {
      console.error('Error fetching attendance logs', err)
    } finally {
      setLoading(false)
    }
  }

  // Fetch initial logs and camera lists
  useEffect(() => {
    const fetchCameras = async () => {
      try {
        const res = await fetch('/cameras/list', { headers })
        if (res.ok) {
          const data = await res.json()
          setCameras(data)
        }
      } catch (err) {
        console.error(err)
      }
    }
    fetchCameras()
    fetchHistory()
  }, [])

  return (
    <div>
      {/* Search and Filters row */}
      <div className="card">
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '14px', marginBottom: '14px' }}>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label>Search roll no / name</label>
            <input
              type="text"
              className="form-control"
              placeholder="Filter by name..."
              value={search}
              onChange={e => setSearch(e.target.value)}
            />
          </div>

          <div className="form-group" style={{ marginBottom: 0 }}>
            <label>Start Date</label>
            <input
              type="date"
              className="form-control"
              value={startDate}
              onChange={e => setStartDate(e.target.value)}
            />
          </div>

          <div className="form-group" style={{ marginBottom: 0 }}>
            <label>End Date</label>
            <input
              type="date"
              className="form-control"
              value={endDate}
              onChange={e => setEndDate(e.target.value)}
            />
          </div>

          <div className="form-group" style={{ marginBottom: 0 }}>
            <label>Category</label>
            <select className="form-control" value={personType} onChange={e => setPersonType(e.target.value)}>
              <option value="">All</option>
              <option value="student">Student</option>
              <option value="teacher">Teacher</option>
              <option value="staff">Staff</option>
            </select>
          </div>

          <div className="form-group" style={{ marginBottom: 0 }}>
            <label>Camera Source</label>
            <select className="form-control" value={cameraId} onChange={e => setCameraId(e.target.value)}>
              <option value="">All</option>
              {cameras.map(c => (
                <option key={c.id} value={c.id}>
                  {c.camera_name}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
          <button className="btn btn-ghost" onClick={() => {
            setSearch('')
            setStartDate('')
            setEndDate('')
            setPersonType('')
            setCameraId('')
          }}>
            Reset Filters
          </button>
          <button className="btn btn-crimson" onClick={fetchHistory}>
            <Filter size={16} /> Apply Filters
          </button>
        </div>
      </div>

      {/* Attendance log table */}
      <div className="card">
        <div className="table-responsive">
          <table className="table">
            <thead>
              <tr>
                <th>Student Name</th>
                <th>Roll Number</th>
                <th>Department</th>
                <th>Category</th>
                <th>Camera Entrance</th>
                <th>Timestamp</th>
                <th>Logs Note</th>
                <th>Deduplicated Status</th>
              </tr>
            </thead>
            <tbody>
              {records.map(r => (
                <tr key={r.id}>
                  <td style={{ fontWeight: 700, color: 'var(--ink-900)' }}>{r.person_name}</td>
                  <td>
                    <span className="mono" style={{ fontWeight: 600 }}>{r.person_id || 'N/A'}</span>
                  </td>
                  <td>{r.department || 'N/A'}</td>
                  <td>
                    <span className="badge badge-neutral" style={{ textTransform: 'capitalize' }}>
                      {r.person_type}
                    </span>
                  </td>
                  <td>{r.camera_name}</td>
                  <td className="mono">{new Date(r.first_entry_time).toLocaleString()}</td>
                  <td style={{ fontSize: '11px', color: 'var(--ink-muted)' }}>{r.notes || 'Auto-detection'}</td>
                  <td>
                    <span className="badge badge-good">Present</span>
                  </td>
                </tr>
              ))}

              {records.length === 0 && (
                <tr>
                  <td colSpan={8} style={{ textAlign: 'center', padding: '32px', color: 'var(--ink-muted)' }}>
                    {loading ? 'Searching historical archives...' : 'No attendance logs matched filters.'}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

// ==========================================
// 4. UNKNOWN BIOMETRIC REVIEW VIEW
// ==========================================
function UnknownReviewView({ headers }: { headers: any }) {
  const [observations, setObservations] = useState<UnknownObservation[]>([])
  const [people, setPeople] = useState<Person[]>([])
  const [loading, setLoading] = useState(true)
  const [resolveObs, setResolveObs] = useState<UnknownObservation | null>(null)
  const [targetPersonId, setTargetPersonId] = useState('')
  const [searchPerson, setSearchPerson] = useState('')
  const [resolveSuccess, setResolveSuccess] = useState('')
  const [resolveError, setResolveError] = useState('')
  const [discardingAll, setDiscardingAll] = useState(false)
  const [actionNotice, setActionNotice] = useState<{ type: 'success' | 'error'; text: string } | null>(null)

  const fetchUnknowns = async () => {
    try {
      const res = await fetch('/attendance/unknown', { headers })
      if (res.ok) {
        const data = await res.json()
        setObservations(data)
      }
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const fetchPeople = async () => {
    try {
      const res = await fetch('/people/list?active_only=true', { headers })
      if (res.ok) {
        const data = await res.json()
        setPeople(data)
      }
    } catch (err) {
      console.error(err)
    }
  }

  useEffect(() => {
    fetchUnknowns()
    fetchPeople()
  }, [])

  const handleResolveClick = (obs: UnknownObservation) => {
    setResolveObs(obs)
    setTargetPersonId('')
    setSearchPerson('')
    setResolveSuccess('')
    setResolveError('')
  }

  const handleDiscardClick = async (obsId: number) => {
    if (!window.confirm('Are you sure you want to discard this face observation?')) {
      return
    }

    try {
      const res = await fetch(`/attendance/discard/${obsId}`, {
        method: 'DELETE',
        headers
      })
      
      if (res.ok) {
        setObservations(prev => prev.filter(o => o.id !== obsId))
      } else {
        const data = await res.json()
        alert(data.detail || 'Failed to discard face observation')
      }
    } catch (err: any) {
      alert(err.message || 'Failed to discard face observation')
    }
  }

  const handleDiscardAllClick = async () => {
    if (observations.length === 0) return

    const confirmMsg = observations.length === 1
      ? 'Are you sure you want to discard 1 unknown face observation? This cannot be undone.'
      : `Are you sure you want to discard all ${observations.length} unknown face observations? This cannot be undone.`

    if (!window.confirm(confirmMsg)) {
      return
    }

    setDiscardingAll(true)
    setActionNotice(null)
    try {
      const res = await fetch('/attendance/discard-all', {
        method: 'DELETE',
        headers
      })

      const data = await res.json()
      if (res.ok) {
        setObservations([])
        setActionNotice({
          type: 'success',
          text: data.message || 'All unknown face observations have been discarded.'
        })
        setTimeout(() => setActionNotice(null), 4000)
      } else {
        const errorMsg = data.detail || 'Failed to discard all face observations.'
        setActionNotice({ type: 'error', text: errorMsg })
        alert(errorMsg)
      }
    } catch (err: any) {
      const errorMsg = err.message || 'Failed to discard all face observations.'
      setActionNotice({ type: 'error', text: errorMsg })
      alert(errorMsg)
    } finally {
      setDiscardingAll(false)
    }
  }

  const handleResolveSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!resolveObs || !targetPersonId) return

    setResolveError('')
    setResolveSuccess('')
    try {
      const res = await fetch(`/attendance/resolve/${resolveObs.id}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...headers
        },
        body: JSON.stringify({ person_id: targetPersonId })
      })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || 'Association failed')
      }
      setResolveSuccess('Face successfully associated and attendance updated!')
      // Remove from list
      setObservations(prev => prev.filter(o => o.id !== resolveObs.id))
      setTimeout(() => setResolveObs(null), 1500)
    } catch (err: any) {
      setResolveError(err.message || 'Failed to resolve')
    }
  }

  const filteredPeople = people.filter(p =>
    p.name.toLowerCase().includes(searchPerson.toLowerCase()) ||
    p.person_id.toLowerCase().includes(searchPerson.toLowerCase())
  )

  return (
    <div>
      <div className="card">
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '14px', alignItems: 'center', justifyContent: 'space-between' }}>
          <p style={{ color: 'var(--ink-muted)', margin: 0, maxWidth: '700px' }}>
            Review face observations captured by camera feeds that did not match any registered person above the confidence threshold. 
            You can manually resolve/link them to students or staff members below.
          </p>
          <button
            className="btn btn-danger"
            onClick={handleDiscardAllClick}
            disabled={observations.length === 0 || discardingAll || loading}
            style={{ display: 'inline-flex', alignItems: 'center', gap: '8px' }}
            title={observations.length === 0 ? "No unknown faces to discard" : "Discard all unknown faces"}
          >
            <Trash2 size={16} />
            {discardingAll ? 'Discarding...' : 'Discard All Faces'}
          </button>
        </div>

        {actionNotice && (
          <div
            style={{
              marginTop: '16px',
              padding: '10px 14px',
              borderRadius: '8px',
              backgroundColor: actionNotice.type === 'success' ? '#E4F3E9' : '#FBEAEA',
              color: actionNotice.type === 'success' ? 'var(--good)' : 'var(--bad)',
              fontSize: '13px',
              fontWeight: 600,
              display: 'flex',
              alignItems: 'center',
              gap: '8px'
            }}
          >
            {actionNotice.type === 'success' ? '✓' : '✗'} {actionNotice.text}
          </div>
        )}
      </div>

      {/* Gallery showing snapshots of unknown faces */}
      <div className="unknown-gallery">
        {observations.map(obs => (
          <div key={obs.id} className="unknown-card">
            <div className="unknown-image-wrapper">
              {obs.snapshot_path ? (
                <img src={obs.snapshot_path} alt="Unknown Face snapshot" />
              ) : (
                <div style={{ display: 'flex', width: '100%', height: '100%', alignItems: 'center', justifyContent: 'center', backgroundColor: 'var(--ink-900)', color: 'white' }}>
                  <Camera size={32} />
                </div>
              )}
            </div>
            <div className="unknown-details">
              <div className="unknown-meta">
                <div className="unknown-meta-item">
                  <span>Camera:</span>
                  <span className="value">{obs.camera_name}</span>
                </div>
                <div className="unknown-meta-item">
                  <span>Time:</span>
                  <span className="value">{new Date(obs.observed_at).toLocaleTimeString()}</span>
                </div>
                <div className="unknown-meta-item">
                  <span>Date:</span>
                  <span className="value">{new Date(obs.observed_at).toLocaleDateString()}</span>
                </div>
                <div className="unknown-meta-item">
                  <span>Confidence:</span>
                  <span className="value">{(obs.confidence * 100).toFixed(0)}%</span>
                </div>
              </div>

              <div style={{ display: 'flex', gap: '8px', marginTop: '4px' }}>
                <button className="btn btn-sm btn-gold" style={{ flex: 1, justifyContent: 'center' }} onClick={() => handleResolveClick(obs)}>
                  Resolve
                </button>
                <button className="btn btn-sm btn-danger" style={{ flex: 1, justifyContent: 'center' }} onClick={() => handleDiscardClick(obs.id)}>
                  Discard
                </button>
              </div>
            </div>
          </div>
        ))}

        {observations.length === 0 && (
          <div style={{ gridColumn: '1 / -1', padding: '40px', textAlign: 'center', color: 'var(--ink-muted)' }}>
            {loading ? 'Checking biometric folder...' : 'No unresolved unknown faces detected.'}
          </div>
        )}
      </div>

      {/* RESOLUTION MODAL */}
      {resolveObs && (
        <div className="modal-overlay">
          <div className="modal-box" style={{ maxWidth: '440px' }}>
            <div className="modal-header">
              <h2>Resolve Unidentified Face</h2>
              <button className="btn-close" onClick={() => setResolveObs(null)}>
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleResolveSubmit}>
              <div style={{ display: 'flex', gap: '14px', marginBottom: '20px', alignItems: 'center' }}>
                <div style={{ width: '80px', height: '80px', borderRadius: '8px', overflow: 'hidden', backgroundColor: 'var(--surface-alt)', border: '1px solid var(--line)' }}>
                  {resolveObs.snapshot_path ? (
                    <img src={resolveObs.snapshot_path} alt="Cropped unknown" style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                  ) : (
                    <div style={{ display: 'flex', width: '100%', height: '100%', alignItems: 'center', justifyContent: 'center' }}>
                      <Camera size={24} />
                    </div>
                  )}
                </div>
                <div>
                  <div style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>
                    Captured Event
                  </div>
                  <div style={{ fontWeight: 600 }}>{resolveObs.camera_name}</div>
                  <div style={{ fontSize: '12px', color: 'var(--ink-muted)' }}>
                    {new Date(resolveObs.observed_at).toLocaleString()}
                  </div>
                </div>
              </div>

              <div className="form-group">
                <label>Search and Link to Registered Person</label>
                <input
                  type="text"
                  className="form-control"
                  placeholder="Type name or student ID..."
                  value={searchPerson}
                  onChange={e => setSearchPerson(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label>Select Match</label>
                <select
                  className="form-control"
                  value={targetPersonId}
                  onChange={e => setTargetPersonId(e.target.value)}
                  required
                >
                  <option value="">-- Choose Person --</option>
                  {filteredPeople.map(p => (
                    <option key={p.person_id} value={p.person_id}>
                      {p.name} ({p.person_id}) - {p.person_type}
                    </option>
                  ))}
                </select>
                {filteredPeople.length === 0 && (
                  <span style={{ fontSize: '11.5px', color: 'var(--bad)', fontWeight: 600 }}>
                    No matching active person found.
                  </span>
                )}
              </div>

              {resolveError && (
                <div style={{ color: 'var(--bad)', fontSize: '12px', margin: '12px 0', fontWeight: 600 }}>
                  ✗ {resolveError}
                </div>
              )}

              {resolveSuccess && (
                <div style={{ color: 'var(--good)', fontSize: '12px', margin: '12px 0', fontWeight: 600 }}>
                  ✓ {resolveSuccess}
                </div>
              )}

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '20px' }}>
                <button type="button" className="btn btn-ghost" onClick={() => setResolveObs(null)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-gold" disabled={!targetPersonId || !!resolveSuccess}>
                  Confirm Identity Link
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

// ==========================================
// 5. CAMERA CONFIG VIEW
// ==========================================
function CamerasView({ headers }: { headers: any }) {
  const [cameras, setCameras] = useState<CameraConfig[]>([])
  const [loading, setLoading] = useState(true)
  
  // Add Modal States
  const [showAddModal, setShowAddModal] = useState(false)
  const [formName, setFormName] = useState('')
  const [formUrl, setFormUrl] = useState('')
  const [formLoc, setFormLoc] = useState('')
  const [formError, setFormError] = useState('')
  const [formSuccess, setFormSuccess] = useState('')

  // Edit Modal States
  const [showEditModal, setShowEditModal] = useState(false)
  const [editingCamera, setEditingCamera] = useState<CameraConfig | null>(null)
  const [editFormName, setEditFormName] = useState('')
  const [editFormUrl, setEditFormUrl] = useState('')
  const [editFormLoc, setEditFormLoc] = useState('')
  const [editFormError, setEditFormError] = useState('')
  const [editFormSuccess, setEditFormSuccess] = useState('')

  const fetchCameras = async () => {
    try {
      const res = await fetch('/cameras/list', { headers })
      if (res.ok) {
        const data = await res.json()
        setCameras(data)
      }
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchCameras()
  }, [])

  const handleToggleStream = async (id: number, currentStatus: boolean) => {
    try {
      const res = await fetch(`/cameras/toggle/${id}?active=${!currentStatus}`, {
        method: 'PUT',
        headers
      })
      if (res.ok) {
        setCameras(prev =>
          prev.map(c => (c.id === id ? { ...c, is_active: !currentStatus } : c))
        )
      }
    } catch (err) {
      console.error(err)
    }
  }

  const handleAddSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setFormError('')
    setFormSuccess('')
    try {
      const params = new URLSearchParams()
      params.append('camera_name', formName)
      params.append('rtsp_url', formUrl)
      params.append('location', formLoc)

      const res = await fetch(`/cameras/add?${params.toString()}`, {
        method: 'POST',
        headers
      })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || 'Failed to add camera')
      }
      setFormSuccess('Camera registered successfully!')
      setFormName('')
      setFormUrl('')
      setFormLoc('')
      fetchCameras()
    } catch (err: any) {
      setFormError(err.message || 'Error adding camera')
    }
  }

  const handleEditClick = (c: CameraConfig) => {
    setEditingCamera(c)
    setEditFormName(c.camera_name)
    setEditFormUrl(c.rtsp_url || '')
    setEditFormLoc(c.location)
    setEditFormError('')
    setEditFormSuccess('')
    setShowEditModal(true)
  }

  const handleEditSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!editingCamera) return
    setEditFormError('')
    setEditFormSuccess('')
    try {
      const res = await fetch(`/cameras/update/${editingCamera.id}`, {
        method: 'PUT',
        headers: {
          ...headers,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          camera_name: editFormName,
          rtsp_url: editFormUrl,
          location: editFormLoc
        })
      })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || 'Failed to update camera')
      }
      setEditFormSuccess('Camera updated successfully!')
      fetchCameras()
      setTimeout(() => setShowEditModal(false), 800)
    } catch (err: any) {
      setEditFormError(err.message || 'Error updating camera')
    }
  }

  const handleDeleteCamera = async (id: number, name: string) => {
    if (!window.confirm(`Are you absolutely sure you want to delete camera stream '${name}'? This will also remove all associated historical face observations and attendance records recorded from this camera.`)) {
      return
    }
    try {
      const res = await fetch(`/cameras/delete/${id}`, {
        method: 'DELETE',
        headers
      })
      if (res.ok) {
        setCameras(prev => prev.filter(c => c.id !== id))
      } else {
        const data = await res.json()
        alert(data.detail || 'Failed to delete camera')
      }
    } catch (err) {
      console.error(err)
      alert('Error deleting camera')
    }
  }

  return (
    <div>
      <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <p style={{ color: 'var(--ink-muted)', margin: 0 }}>
          Manage CCTV streams that input into the face recognition AI pipeline. You can temporarily enable/disable processing.
        </p>
        <button className="btn btn-crimson" onClick={() => setShowAddModal(true)}>
          <Plus size={16} /> Add Camera Stream
        </button>
      </div>

      {/* Grid of cameras */}
      <div className="card">
        <div className="table-responsive">
          <table className="table">
            <thead>
              <tr>
                <th>Camera ID</th>
                <th>Identifier Name</th>
                <th>Physical Location</th>
                <th>Status</th>
                <th>AI Processing Ingest</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {cameras.map(c => (
                <tr key={c.id}>
                  <td className="mono" style={{ fontWeight: 600 }}>{c.id}</td>
                  <td style={{ fontWeight: 700, color: 'var(--ink-900)' }}>{c.camera_name}</td>
                  <td>{c.location}</td>
                  <td>
                    <span className={`badge ${c.is_online ? 'badge-good' : 'badge-bad'}`}>
                      {c.is_online ? 'Online' : 'Offline'}
                    </span>
                  </td>
                  <td>
                    <button
                      className={`btn btn-sm ${c.is_active ? 'btn-danger' : 'btn-gold'}`}
                      onClick={() => handleToggleStream(c.id, c.is_active)}
                    >
                      {c.is_active ? 'Disable Stream' : 'Enable Stream'}
                    </button>
                  </td>
                  <td>
                    <div style={{ display: 'flex', gap: '8px' }}>
                      <button className="btn btn-sm btn-outline" onClick={() => handleEditClick(c)}>
                        Edit
                      </button>
                      <button className="btn btn-sm btn-danger" onClick={() => handleDeleteCamera(c.id, c.camera_name)}>
                        <Trash2 size={12} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}

              {cameras.length === 0 && (
                <tr>
                  <td colSpan={6} style={{ textAlign: 'center', padding: '32px', color: 'var(--ink-muted)' }}>
                    {loading ? 'Scanning networks...' : 'No cameras registered.'}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* ADD CAMERA MODAL */}
      {showAddModal && (
        <div className="modal-overlay">
          <div className="modal-box">
            <div className="modal-header">
              <h2>Add Network CCTV Stream</h2>
              <button className="btn-close" onClick={() => { setShowAddModal(false); setFormError(''); setFormSuccess(''); }}>
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleAddSubmit}>
              <div className="form-group">
                <label>Identifier Name *</label>
                <input
                  type="text"
                  className="form-control"
                  placeholder="e.g. main_entrance_east"
                  value={formName}
                  onChange={e => setFormName(e.target.value)}
                  required
                />
              </div>

              <div className="form-group">
                <label>Stream URL (RTSP / USB Port) *</label>
                <input
                  type="text"
                  className="form-control"
                  placeholder="rtsp://admin:pass@192.168.10.50:554/live or 0"
                  value={formUrl}
                  onChange={e => setFormUrl(e.target.value)}
                  required
                />
              </div>

              <div className="form-group">
                <label>Physical Location *</label>
                <input
                  type="text"
                  className="form-control"
                  placeholder="e.g. Main Gate East Face"
                  value={formLoc}
                  onChange={e => setFormLoc(e.target.value)}
                  required
                />
              </div>

              {formError && (
                <div style={{ color: 'var(--bad)', fontSize: '12px', margin: '12px 0', fontWeight: 600 }}>
                  ✗ {formError}
                </div>
              )}

              {formSuccess && (
                <div style={{ color: 'var(--good)', fontSize: '12px', margin: '12px 0', fontWeight: 600 }}>
                  ✓ {formSuccess}
                </div>
              )}

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '20px' }}>
                <button type="button" className="btn btn-ghost" onClick={() => { setShowAddModal(false); setFormError(''); setFormSuccess(''); }}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-crimson">
                  Register Camera
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* EDIT CAMERA MODAL */}
      {showEditModal && (
        <div className="modal-overlay">
          <div className="modal-box">
            <div className="modal-header">
              <h2>Edit Network CCTV Stream</h2>
              <button className="btn-close" onClick={() => { setShowEditModal(false); setEditFormError(''); setEditFormSuccess(''); }}>
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleEditSubmit}>
              <div className="form-group">
                <label>Identifier Name *</label>
                <input
                  type="text"
                  className="form-control"
                  placeholder="e.g. main_entrance_east"
                  value={editFormName}
                  onChange={e => setEditFormName(e.target.value)}
                  required
                />
              </div>

              <div className="form-group">
                <label>Stream URL (RTSP / USB Port) *</label>
                <input
                  type="text"
                  className="form-control"
                  placeholder="rtsp://admin:pass@192.168.10.50:554/live or 0"
                  value={editFormUrl}
                  onChange={e => setEditFormUrl(e.target.value)}
                  required
                />
              </div>

              <div className="form-group">
                <label>Physical Location *</label>
                <input
                  type="text"
                  className="form-control"
                  placeholder="e.g. Main Gate East Face"
                  value={editFormLoc}
                  onChange={e => setEditFormLoc(e.target.value)}
                  required
                />
              </div>

              {editFormError && (
                <div style={{ color: 'var(--bad)', fontSize: '12px', margin: '12px 0', fontWeight: 600 }}>
                  ✗ {editFormError}
                </div>
              )}

              {editFormSuccess && (
                <div style={{ color: 'var(--good)', fontSize: '12px', margin: '12px 0', fontWeight: 600 }}>
                  ✓ {editFormSuccess}
                </div>
              )}

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '20px' }}>
                <button type="button" className="btn btn-ghost" onClick={() => { setShowEditModal(false); setEditFormError(''); setEditFormSuccess(''); }}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-crimson">
                  Save Changes
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

// ==========================================
// 6. REPORTS VIEW
// ==========================================
function ReportsView({ headers: _headers }: { headers: any }) {
  const [startDate, setStartDate] = useState(new Date().toISOString().split('T')[0])
  const [endDate, setEndDate] = useState(new Date().toISOString().split('T')[0])
  const [personType, setPersonType] = useState('')
  const [exportLoading, setExportLoading] = useState(false)

  const handleExportCSV = () => {
    setExportLoading(true)
    const params = new URLSearchParams()
    if (startDate) params.append('start_date', startDate)
    if (endDate) params.append('end_date', endDate)
    if (personType) params.append('person_type', personType)

    // Simply open the API download url in browser
    const url = `/reports/export?${params.toString()}`
    window.open(url, '_blank')
    setExportLoading(false)
  }

  return (
    <div>
      <div className="card" style={{ maxWidth: '640px', margin: '0 auto' }}>
        <div className="card-header">
          <h2>Generate Attendance Reports</h2>
        </div>

        <p style={{ color: 'var(--ink-muted)', marginBottom: '24px' }}>
          Select custom parameters below to generate and export attendance records. Reports are exported directly into CSV format for import into excel or school registry software.
        </p>

        <div className="form-group">
          <label>Start Date</label>
          <input
            type="date"
            className="form-control"
            value={startDate}
            onChange={e => setStartDate(e.target.value)}
          />
        </div>

        <div className="form-group">
          <label>End Date</label>
          <input
            type="date"
            className="form-control"
            value={endDate}
            onChange={e => setEndDate(e.target.value)}
          />
        </div>

        <div className="form-group" style={{ marginBottom: '28px' }}>
          <label>Role Category</label>
          <select className="form-control" value={personType} onChange={e => setPersonType(e.target.value)}>
            <option value="">All Categories</option>
            <option value="student">Students</option>
            <option value="teacher">Teachers</option>
            <option value="staff">Staff Members</option>
          </select>
        </div>

        <button className="btn btn-crimson btn-full" onClick={handleExportCSV} disabled={exportLoading}>
          <Download size={18} /> {exportLoading ? 'Compiling Report...' : 'Download Attendance Report (CSV)'}
        </button>
      </div>
    </div>
  )
}
