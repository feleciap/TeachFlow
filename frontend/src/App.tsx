import { useState } from 'react'
import './App.css'
import './theme.css'
import { AuthProvider } from './auth/AuthProvider'
import { useAuth } from './auth/useAuth'
import { getPendingInvite, getPendingJoin } from './invite'
import { TopBar } from './components/TopBar'
import { AppShell } from './screens/AppShell'
import { GuestApp } from './screens/GuestApp'
import { InviteScreen } from './screens/InviteScreen'
import { JoinScreen } from './screens/JoinScreen'
import { LoadingScreen } from './screens/LoadingScreen'
import { WorkspaceSetup } from './screens/WorkspaceSetup'
import { useWorkspace } from './workspace/useWorkspace'
import { WorkspaceProvider } from './workspace/WorkspaceProvider'

/** Вошедший человек: приглашение, общая ссылка учителя, создание страницы или само приложение. */
function Authenticated() {
  const { workspaces } = useWorkspace()
  const [inviteToken, setInviteToken] = useState(getPendingInvite)
  const [joinSlug, setJoinSlug] = useState(getPendingJoin)

  let content

  if (inviteToken) {
    content = <InviteScreen token={inviteToken} onDone={() => setInviteToken(null)} />
  } else if (joinSlug) {
    content = <JoinScreen slug={joinSlug} onDone={() => setJoinSlug(null)} />
  } else if (workspaces.length === 0) {
    content = <WorkspaceSetup onInvite={setInviteToken} />
  } else {
    content = <AppShell />
  }

  return (
    <>
      <TopBar />
      {content}
    </>
  )
}

function Screens() {
  const { status, user } = useAuth()

  if (status === 'loading') return <LoadingScreen />
  if (status === 'anonymous' || !user) return <GuestApp />

  return (
    <WorkspaceProvider>
      <Authenticated />
    </WorkspaceProvider>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <Screens />
    </AuthProvider>
  )
}
