import axios from 'axios'
import { useAuthStore } from '../store/authStore'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

export const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = useAuthStore.getState().token
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Response interceptor to handle token expiration
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config

    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true
      // Could implement token refresh here
      useAuthStore.getState().logout()
      window.location.href = '/login'
    }

    return Promise.reject(error)
  }
)

// Auth API
export const authApi = {
  login: (email: string, password: string) =>
    api.post('/auth/login', { username: email, password }),
  register: (data: any) => api.post('/auth/register', data),
  me: () => api.get('/auth/me'),
}

// Jobs API
export const jobsApi = {
  getAll: (params?: any) => api.get('/jobs', { params }),
  getById: (id: number) => api.get(`/jobs/${id}`),
  create: (data: any) => api.post('/jobs', data),
  update: (id: number, data: any) => api.put(`/jobs/${id}`, data),
  updateStatus: (id: number, status: string, notes?: string) =>
    api.patch(`/jobs/${id}/status`, { status, notes }),
  dispatch: (id: number, data: any) => api.post(`/jobs/${id}/dispatch`, data),
  getToday: () => api.get('/jobs/today'),
}

// Customers API
export const customersApi = {
  getAll: (params?: any) => api.get('/customers', { params }),
  getById: (id: number) => api.get(`/customers/${id}`),
  create: (data: any) => api.post('/customers', data),
  update: (id: number, data: any) => api.put(`/customers/${id}`, data),
  search: (query: string) => api.get('/customers/search', { params: { query } }),
}

// Technicians API
export const techniciansApi = {
  getAll: () => api.get('/technicians'),
  getById: (id: number) => api.get(`/technicians/${id}`),
  update: (id: number, data: any) => api.put(`/technicians/${id}`, data),
  getSchedule: (id: number, params?: any) => 
    api.get(`/technicians/${id}/schedule`, { params }),
  getInventory: (id: number) => api.get(`/technicians/${id}/inventory`),
}

// Dispatch API
export const dispatchApi = {
  getRecommendations: (jobId: number) => 
    api.get(`/dispatch/recommendations/${jobId}`),
  autoAssign: (jobId: number) => 
    api.post(`/dispatch/auto-assign/${jobId}`),
  optimizeRoute: (data: any) => 
    api.post('/dispatch/optimize-route', data),
}

// Dashboard API
export const dashboardApi = {
  getStats: () => api.get('/dashboard/stats'),
  getRevenue: (params?: any) => api.get('/dashboard/revenue', { params }),
  getTechnicianPerformance: (params?: any) => 
    api.get('/dashboard/technician-performance', { params }),
}

// Estimates API
export const estimatesApi = {
  getAll: () => api.get('/estimates'),
  getById: (id: number) => api.get(`/estimates/${id}`),
  create: (data: any) => api.post('/estimates', data),
  update: (id: number, data: any) => api.put(`/estimates/${id}`, data),
  convertToJob: (id: number) => api.post(`/estimates/${id}/convert`),
}

// Invoices API
export const invoicesApi = {
  getAll: () => api.get('/invoices'),
  getById: (id: number) => api.get(`/invoices/${id}`),
  create: (data: any) => api.post('/invoices', data),
  addPayment: (id: number, data: any) => api.post(`/invoices/${id}/payments`, data),
  getOverdue: () => api.get('/invoices/overdue'),
}

// Parts API
export const partsApi = {
  getAll: () => api.get('/parts'),
  getById: (id: number) => api.get(`/parts/${id}`),
  create: (data: any) => api.post('/parts', data),
  update: (id: number, data: any) => api.put(`/parts/${id}`, data),
  search: (query: string) => api.get('/parts/search', { params: { query } }),
}
