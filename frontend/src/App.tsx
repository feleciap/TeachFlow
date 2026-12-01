import './App.css'
import { AuthProvider } from './auth/AuthProvider'
import { useAuth } from './auth/useAuth'
import { AppShell } from './screens/AppShell'
import { GuestApp } from './screens/GuestApp'
import { LoadingScreen } from './screens/LoadingScreen'
import { RolePickerScreen } from './screens/RolePickerScreen'

function Screens() {
  const { status, user } = useAuth()

  if (status === 'loading') return <LoadingScreen />
  if (status === 'anonymous' || !user) return <GuestApp />
  if (!user.role) return <RolePickerScreen />

  return <AppShell />
}

export default function App() {
  return (
    <AuthProvider>
      <Screens />
    </AuthProvider>
  )
}
