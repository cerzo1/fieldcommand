import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import { authApi } from '../lib/api'
import { useAuthStore } from '../store/authStore'
import toast from 'react-hot-toast'
import { HardHat } from 'lucide-react'

export function Login() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const navigate = useNavigate()
  const { setAuth } = useAuthStore()

  const loginMutation = useMutation({
    mutationFn: () => authApi.login(email, password),
    onSuccess: (response) => {
      const { access_token, refresh_token } = response.data
      // Get user info
      authApi.me().then((userRes) => {
        setAuth(userRes.data, access_token, refresh_token)
        toast.success('Welcome back!')
        navigate('/')
      })
    },
    onError: () => {
      toast.error('Invalid email or password')
    },
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    loginMutation.mutate()
  }

  return (
    <div className="flex min-h-screen bg-gray-50">
      <div className="flex flex-col justify-center flex-1 px-4 py-12 sm:px-6 lg:flex-none lg:px-20 xl:px-24">
        <div className="w-full max-w-sm mx-auto lg:w-96">
          <div className="flex items-center justify-center">
            <HardHat className="w-12 h-12 text-blue-600" />
          </div>
          <h2 className="mt-6 text-3xl font-bold tracking-tight text-center text-gray-900">
            ContractorPro
          </h2>
          <p className="mt-2 text-sm text-center text-gray-600">
            Sign in to manage your field service operations
          </p>

          <div className="mt-8">
            <form onSubmit={handleSubmit} className="space-y-6">
              <div>
                <label htmlFor="email" className="label">
                  Email address
                </label>
                <input
                  id="email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="input"
                  placeholder="admin@example.com"
                />
              </div>

              <div>
                <label htmlFor="password" className="label">
                  Password
                </label>
                <input
                  id="password"
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="input"
                  placeholder="••••••••"
                />
              </div>

              <button
                type="submit"
                disabled={loginMutation.isPending}
                className="w-full btn-primary"
              >
                {loginMutation.isPending ? 'Signing in...' : 'Sign in'}
              </button>
            </form>

            <div className="mt-6 text-center text-sm text-gray-500">
              <p>Demo credentials:</p>
              <p>admin@example.com / admin123</p>
            </div>
          </div>
        </div>
      </div>
      <div className="relative flex-1 hidden w-0 lg:block">
        <div className="absolute inset-0 bg-blue-600">
          <div className="flex items-center justify-center h-full">
            <div className="max-w-md px-8 text-center text-white">
              <h3 className="text-3xl font-bold">
                Complete Field Service Management
              </h3>
              <p className="mt-4 text-lg text-blue-100">
                Streamline your HVAC, plumbing, and electrical operations with intelligent dispatch, automated workflows, and real-time tracking.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
