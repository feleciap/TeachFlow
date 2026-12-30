// Ссылки приходят в адресе: /t/<имя> или ?join=<имя> (общая ссылка учителя) и ?invite=<токен> (личное приглашение).
// Запоминаем их на время входа или регистрации.
const INVITE_KEY = 'tf_invite'
const JOIN_KEY = 'tf_join'

const memory: Record<string, string | null> = { [INVITE_KEY]: null, [JOIN_KEY]: null }

function read(key: string): string | null {
  try {
    return sessionStorage.getItem(key)
  } catch {
    return null
  }
}

function remember(key: string, value: string): void {
  memory[key] = value

  try {
    sessionStorage.setItem(key, value)
  } catch {
    // Останется только копия в памяти.
  }
}

function forget(key: string): void {
  memory[key] = null

  try {
    sessionStorage.removeItem(key)
  } catch {
    // Ничего страшного.
  }
}

// Выполняется один раз при загрузке страницы.
function captureFromUrl(): void {
  const url = new URL(window.location.href)
  let found = false

  for (const [param, key] of [
    ['invite', INVITE_KEY],
    ['join', JOIN_KEY],
  ] as const) {
    const value = url.searchParams.get(param)

    if (!value) continue

    remember(key, value)
    url.searchParams.delete(param)
    found = true
  }

  // Короткая ссылка учителя: /t/<имя>. После неё остаёмся на главной.
  const short = /^\/t\/([A-Za-z0-9-]{3,32})\/?$/.exec(url.pathname)?.[1]

  if (short) {
    remember(JOIN_KEY, short.toLowerCase())
    url.pathname = '/'
    found = true
  }

  // Убираем из адреса, чтобы ссылкой не поделились случайно.
  if (found) {
    window.history.replaceState(null, '', url.pathname + url.search + url.hash)
  }
}

captureFromUrl()

export const getPendingInvite = () => memory[INVITE_KEY] ?? read(INVITE_KEY)
export const clearPendingInvite = () => forget(INVITE_KEY)

/** Имя учителя из его общей ссылки. */
export const getPendingJoin = () => memory[JOIN_KEY] ?? read(JOIN_KEY)
export const clearPendingJoin = () => forget(JOIN_KEY)

export function setPendingJoin(slug: string): void {
  remember(JOIN_KEY, slug)
}

/**
 * Достаёт имя учителя из того, что вставил человек: ссылка сайта (/t/имя или ?join=имя),
 * ссылка бота (start=w_имя), «w_имя» или само имя. Не получилось: null.
 */
export function parseJoinSlug(text: string): string | null {
  const value = text.trim()

  if (!value) return null

  const fromPath = /\/t\/([A-Za-z0-9-]+)/.exec(value)?.[1]
  const fromParam = /[?&](?:join|start)=(?:w_)?([A-Za-z0-9-]+)/.exec(value)?.[1]
  const candidate = (fromPath ?? fromParam ?? value.replace(/^w_/, '')).toLowerCase()

  return /^[a-z0-9-]{3,32}$/.test(candidate) ? candidate : null
}

export function setPendingInvite(token: string): void {
  remember(INVITE_KEY, token)
}

export type ParsedLink = { type: 'invite'; token: string } | { type: 'join'; slug: string }

/**
 * Понимает всё, что человек может вставить: личное приглашение (ссылка сайта ?invite=…, ссылка бота start=inv_…,
 * «inv_…» или сам длинный код) или страницу учителя (ссылка /t/имя, ?join=имя, start=w_имя, имя латиницей).
 * Не поняли: null.
 */
export function parseLink(text: string): ParsedLink | null {
  // Из чата ссылки часто приходят с пробелами, скобками и точкой в конце.
  const value = text.trim().replace(/^[<("'«]+|[>)"'».,;]+$/g, '')

  if (!value) return null

  const token =
    /[?&]invite=([A-Za-z0-9_-]{8,64})/.exec(value)?.[1] ??
    /[?&]start=inv_([A-Za-z0-9_-]{8,64})/.exec(value)?.[1] ??
    /^inv_([A-Za-z0-9_-]{8,64})$/.exec(value)?.[1] ??
    // Личный код длинный (около 22 знаков), имя страницы учителя короткое.
    (/^[A-Za-z0-9_-]{20,64}$/.test(value) ? value : undefined)

  if (token) return { type: 'invite', token }

  const slug = parseJoinSlug(value)

  return slug ? { type: 'join', slug } : null
}
