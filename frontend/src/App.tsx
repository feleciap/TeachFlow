import './App.css'
import { AuthProvider } from './auth/AuthProvider'
import { useAuth } from './auth/useAuth'
import { HomeScreen } from './screens/HomeScreen'
import { LoadingScreen } from './screens/LoadingScreen'
import { LoginScreen } from './screens/LoginScreen'
import { RolePickerScreen } from './screens/RolePickerScreen'

function Screens() {
  const { status, user } = useAuth()

  if (status === 'loading') return <LoadingScreen />
  if (status === 'anonymous' || !user) return <LoginScreen />
  if (!user.role) return <RolePickerScreen />

  return <HomeScreen />
}

export default function App() {
  return (
    <AuthProvider>
      <Screens />
    </AuthProvider>
  )
}
