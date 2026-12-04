// Приглашение приходит в адресе (?invite=...). Запоминаем его на время входа или регистрации.
const KEY = 'tf_invite'

function read(): string | null {
  try {
    return sessionStorage.getItem(KEY)
  } catch {
    return null
  }
}

let memory: string | null = null

// Выполняется один раз при загрузке страницы.
function captureFromUrl(): void {
  const url = new URL(window.location.href)
  const token = url.searchParams.get('invite')

  if (!token) return

  memory = token

  try {
    sessionStorage.setItem(KEY, token)
  } catch {
    // Останется только копия в памяти.
  }

  // Убираем токен из адреса, чтобы им не поделились случайно.
  url.searchParams.delete('invite')
  window.history.replaceState(null, '', url.pathname + url.search + url.hash)
}

captureFromUrl()

export function getPendingInvite(): string | null {
  return memory ?? read()
}

export function clearPendingInvite(): void {
  memory = null

  try {
    sessionStorage.removeItem(KEY)
  } catch {
    // Ничего страшного.
  }
}
