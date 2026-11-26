interface TelegramWebApp {
  initData: string
  ready(): void
  expand(): void
}

declare global {
  interface Window {
    Telegram?: { WebApp?: TelegramWebApp }
  }
}

function getWebApp(): TelegramWebApp | null {
  return window.Telegram?.WebApp ?? null
}

/**
 * Подписанная строка с данными пользователя. Пустая, если страница открыта
 * не из Telegram (обычный браузер): тогда вход возможен только по почте.
 */
export function getInitData(): string {
  return getWebApp()?.initData ?? ''
}

export function prepareWebApp(): void {
  const webApp = getWebApp()

  webApp?.ready()
  webApp?.expand()
}
