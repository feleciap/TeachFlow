export function LoadingScreen() {
  return (
    <main className="screen screen-center" aria-busy="true">
      <div className="spinner" aria-hidden="true" />
      <p className="lead">Загружаем TeachFlow</p>
    </main>
  )
}
