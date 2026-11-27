import axios from 'axios'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000',
  timeout: 15000,
  withCredentials: true,
})

api.interceptors.request.use(config => {
  const credential = localStorage.getItem('dataforge.authCredential')
  if (credential) config.headers.Authorization = `Bearer ${credential}`
  return config
})

api.interceptors.response.use(
  response => response,
  error => {
    if (error.response?.status === 401) window.dispatchEvent(new Event('dataforge:unauthorized'))
    return Promise.reject(error)
  },
)
