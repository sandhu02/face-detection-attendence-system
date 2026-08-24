import React, { useState, useEffect } from 'react'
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
  UserCheck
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
  location: string
  is_active: boolean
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
              <h1>Hira Science College</h1>
              <p>Haroonabad Campus</p>
              <div style={{ marginTop: '24px', fontSize: '13.5px', color: '#C9D2E0' }}>
                Face Recognition Attendance System Portal
              </div>
            </div>
            <div className="login-watermark">DIGNIFIED EDUCATION</div>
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
        <div className="sidebar-logo">
          <h2>Hira Science College</h2>
          <span>Attendance Panel</span>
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
              {cam.is_active ? (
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
              
              <div className="camera-feed-offline" style={{ display: cam.is_active ? 'none' : 'flex' }}>
                <Camera size={40} color="var(--ink-muted)" />
                <div style={{ fontWeight: 600 }}>Stream Disabled / Offline</div>
                <div style={{ fontSize: '11px', color: 'rgba(255,255,255,0.4)' }}>
                  Activate stream in Camera Settings
                </div>
              </div>

              <div className="camera-feed-overlay">
                <span className="camera-feed-label">{cam.camera_name} — {cam.location}</span>
                <span className={`camera-feed-status ${cam.is_active ? 'badge-good' : 'badge-bad'}`}>
                  {cam.is_active ? 'Online' : 'Offline'}
                </span>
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
                  <th>Time (UTC)</th>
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
    </div>
  )
}

// ==========================================
// 2. PEOPLE MANAGEMENT VIEW
// ==========================================
function PeopleView({ headers }: { headers: any }) {
  const [people, setPeople] = useState<Person[]>([])
  const [search, setSearch] = useState('')
  const [personTypeFilter, setPersonTypeFilter] = useState('')
  const [loading, setLoading] = useState(true)
  
  // Modals
  const [showAddModal, setShowAddModal] = useState(false)
  const [showDetailModal, setShowDetailModal] = useState(false)
  const [personDetail, setPersonDetail] = useState<PersonDetail | null>(null)
  
  // Add Form Inputs
  const [formId, setFormId] = useState('')
  const [formName, setFormName] = useState('')
  const [formType, setFormType] = useState('student')
  const [formDept, setFormDept] = useState('')
  const [formFile, setFormFile] = useState<File | null>(null)
  const [formError, setFormError] = useState('')
  const [formSuccess, setFormSuccess] = useState('')
  const [submitLoading, setSubmitLoading] = useState(false)

  const fetchPeople = async () => {
    try {
      const res = await fetch('/people/list?active_only=false', { headers })
      if (res.ok) {
        const data = await res.json()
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

  // Show detailed modal
  const handleViewDetail = async (personId: string) => {
    setPersonDetail(null)
    setShowDetailModal(true)
    try {
      const res = await fetch(`/people/detail/${personId}`, { headers })
      if (res.ok) {
        const data = await res.json()
        setPersonDetail(data)
      }
    } catch (err) {
      console.error('Error loading person detail', err)
    }
  }

  // Toggle active status
  const handleToggleActive = async (personId: string, currentStatus: boolean) => {
    try {
      const res = await fetch(`/people/toggle/${personId}?active=${!currentStatus}`, {
        method: 'PUT',
        headers
      })
      if (res.ok) {
        setPeople(prev =>
          prev.map(p => (p.person_id === personId ? { ...p, is_active: !currentStatus } : p))
        )
      }
    } catch (err) {
      console.error('Failed to toggle status', err)
    }
  }

  // Delete person
  const handleDeletePerson = async (personId: string) => {
    if (!window.confirm(`Are you absolutely sure you want to delete person '${personId}'? This will remove all their biometric signatures.`)) {
      return
    }
    try {
      const res = await fetch(`/people/delete/${personId}`, {
        method: 'DELETE',
        headers
      })
      if (res.ok) {
        setPeople(prev => prev.filter(p => p.person_id !== personId))
        if (showDetailModal) setShowDetailModal(false)
      }
    } catch (err) {
      console.error('Failed to delete person', err)
    }
  }

  // Handle Enrollment submit
  const handleEnrollSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setFormError('')
    setFormSuccess('')
    if (!formFile) {
      setFormError('Please select a face image file for enrollment.')
      return
    }

    setSubmitLoading(true)
    const formData = new FormData()
    formData.append('person_id', formId)
    formData.append('name', formName)
    formData.append('person_type', formType)
    if (formDept) formData.append('department', formDept)
    formData.append('image', formFile)

    try {
      const res = await fetch('/people/enroll', {
        method: 'POST',
        headers: {
          'Authorization': headers['Authorization'] // Leave out Content-Type for multipart boundaries
        },
        body: formData
      })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || 'Enrollment failed')
      }
      setFormSuccess('Person successfully enrolled!')
      setFormId('')
      setFormName('')
      setFormDept('')
      setFormFile(null)
      // Refresh list
      fetchPeople()
    } catch (err: any) {
      setFormError(err.message || 'Face detection or image quality check failed. Ensure the face is frontal and clear.')
    } finally {
      setSubmitLoading(false)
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

          <button className="btn btn-crimson" onClick={() => setShowAddModal(true)}>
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
                <th>Roll No / ID</th>
                <th>Department</th>
                <th>Category</th>
                <th>Enrollment Date</th>
                <th>Face Signatures</th>
                <th>Active Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredPeople.map(p => (
                <tr key={p.person_id}>
                  <td>
                    <div style={{ fontWeight: 700, color: 'var(--ink-900)' }}>{p.name}</div>
                  </td>
                  <td>
                    <span className="mono" style={{ fontWeight: 600 }}>{p.person_id}</span>
                  </td>
                  <td>{p.department || 'Matric/FSc'}</td>
                  <td>
                    <span className="badge badge-neutral" style={{ textTransform: 'capitalize' }}>
                      {p.person_type}
                    </span>
                  </td>
                  <td className="mono">{new Date(p.enrollment_date).toLocaleDateString()}</td>
                  <td>
                    <span className="badge badge-good">{p.num_embeddings} photo(s)</span>
                  </td>
                  <td>
                    <button
                      className={`btn btn-sm ${p.is_active ? 'btn-gold' : 'btn-ghost'}`}
                      onClick={() => handleToggleActive(p.person_id, p.is_active)}
                    >
                      {p.is_active ? 'Active' : 'Deactivated'}
                    </button>
                  </td>
                  <td>
                    <div style={{ display: 'flex', gap: '8px' }}>
                      <button className="btn btn-sm btn-outline" onClick={() => handleViewDetail(p.person_id)}>
                        Details
                      </button>
                      <button className="btn btn-sm btn-danger" onClick={() => handleDeletePerson(p.person_id)}>
                        <Trash2 size={12} />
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
          <div className="modal-box">
            <div className="modal-header">
              <h2>Enroll Student/Staff Member</h2>
              <button className="btn-close" onClick={() => { setShowAddModal(false); setFormError(''); setFormSuccess(''); }}>
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleEnrollSubmit}>
              <div className="form-group">
                <label>Roll Number / ID *</label>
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

              <div className="form-group">
                <label>Department / Class</label>
                <input
                  type="text"
                  className="form-control"
                  placeholder="e.g. Pre-Engineering / Pre-Medical / ICS"
                  value={formDept}
                  onChange={e => setFormDept(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label>Frontal Face Portrait *</label>
                <input
                  type="file"
                  className="form-control"
                  accept="image/jpeg,image/png"
                  onChange={e => setFormFile(e.target.files?.[0] || null)}
                  required
                />
                <span style={{ fontSize: '11px', color: 'var(--ink-muted)' }}>
                  Upload a high-quality, front-facing portrait. Must contain a single face.
                </span>
              </div>

              {formError && (
                <div style={{ color: 'var(--bad)', margin: '12px 0', fontSize: '12px', fontWeight: 600 }}>
                  ✗ {formError}
                </div>
              )}

              {formSuccess && (
                <div style={{ color: 'var(--good)', margin: '12px 0', fontSize: '12px', fontWeight: 600 }}>
                  ✓ {formSuccess}
                </div>
              )}

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '20px' }}>
                <button
                  type="button"
                  className="btn btn-ghost"
                  onClick={() => { setShowAddModal(false); setFormError(''); setFormSuccess(''); }}
                  disabled={submitLoading}
                >
                  Cancel
                </button>
                <button type="submit" className="btn btn-crimson" disabled={submitLoading}>
                  {submitLoading ? 'Registering...' : 'Enroll & Index'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL 2: PERSON DETAILS & EMBEDDINGS */}
      {showDetailModal && (
        <div className="modal-overlay">
          <div className="modal-box" style={{ maxWidth: '580px' }}>
            <div className="modal-header">
              <h2>Student Enrollment File</h2>
              <button className="btn-close" onClick={() => setShowDetailModal(false)}>
                <X size={20} />
              </button>
            </div>

            {personDetail ? (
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
                  <div>
                    <label style={{ fontSize: '11px', color: 'var(--ink-muted)', textTransform: 'uppercase', fontWeight: 700 }}>Department</label>
                    <div>{personDetail.department || 'N/A'}</div>
                  </div>
                </div>

                <div style={{ borderTop: '1px solid var(--line)', paddingTop: '16px', marginBottom: '20px' }}>
                  <h3 style={{ fontSize: '13px', marginBottom: '10px' }}>Enrolled Biometric Photos</h3>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px' }}>
                    {personDetail.embeddings.map((emb) => (
                      <div key={emb.id} style={{ border: '1px solid var(--line)', borderRadius: '8px', overflow: 'hidden', backgroundColor: 'var(--surface-alt)' }}>
                        <div style={{ width: '100%', aspectRatio: '1', overflow: 'hidden' }}>
                          <img
                            // Serve the absolute path from backend. The static file directory is mapped.
                            // e.g. emb.image_path could be C:\MyFiles\...\storage\enrollment\STU001\file.jpg
                            // Our backend mounted /storage/ to storage/
                            // Let's resolve the path. In python backend: /storage/enrollment/STU001/...
                            // The database stores path, let's extract relative /storage/enrollment/...
                            src={`/storage/enrollment/${personDetail.person_id}/${emb.image_path.split(pathSeparator()).pop()}`}
                            alt="Enrollment face"
                            style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                            onError={(e) => {
                              // If absolute path fails, fallback to endpoint if we just proxy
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
                  <button className="btn btn-danger btn-sm" onClick={() => handleDeletePerson(personDetail.person_id)}>
                    <Trash2 size={12} /> Delete enrollment files
                  </button>
                  <button className="btn btn-ghost btn-sm" onClick={() => setShowDetailModal(false)}>
                    Close
                  </button>
                </div>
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
                <th>Timestamp (UTC)</th>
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
        <p style={{ color: 'var(--ink-muted)' }}>
          Review face observations captured by camera feeds that did not match any registered person above the confidence threshold. 
          You can manually resolve/link them to students or staff members below.
        </p>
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

              <button className="btn btn-sm btn-gold btn-full" onClick={() => handleResolveClick(obs)}>
                Resolve Identity
              </button>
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
  const [showAddModal, setShowAddModal] = useState(false)
  const [formName, setFormName] = useState('')
  const [formUrl, setFormUrl] = useState('')
  const [formLoc, setFormLoc] = useState('')
  const [formError, setFormError] = useState('')
  const [formSuccess, setFormSuccess] = useState('')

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
              </tr>
            </thead>
            <tbody>
              {cameras.map(c => (
                <tr key={c.id}>
                  <td className="mono" style={{ fontWeight: 600 }}>{c.id}</td>
                  <td style={{ fontWeight: 700, color: 'var(--ink-900)' }}>{c.camera_name}</td>
                  <td>{c.location}</td>
                  <td>
                    <span className={`badge ${c.is_active ? 'badge-good' : 'badge-bad'}`}>
                      {c.is_active ? 'Online' : 'Offline'}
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
                </tr>
              ))}

              {cameras.length === 0 && (
                <tr>
                  <td colSpan={5} style={{ textAlign: 'center', padding: '32px', color: 'var(--ink-muted)' }}>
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
