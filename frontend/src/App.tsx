import { useState } from 'react'
import './App.css'
import { AuthProvider } from './auth/AuthProvider'
import { useAuth } from './auth/useAuth'
import { getPendingInvite } from './invite'
import { AppShell } from './screens/AppShell'
import { GuestApp } from './screens/GuestApp'
import { InviteScreen } from './screens/InviteScreen'
import { LoadingScreen } from './screens/LoadingScreen'

function Screens() {
  const { status, user } = useAuth()
  const [inviteToken, setInviteToken] = useState(getPendingInvite)

  if (status === 'loading') return <LoadingScreen />
  if (status === 'anonymous' || !user) return <GuestApp />

  if (inviteToken) {
    return <InviteScreen token={inviteToken} onDone={() => setInviteToken(null)} />
  }

  return <AppShell />
}

export default function App() {
  return (
    <AuthProvider>
      <Screens />
    </AuthProvider>
  )
}
