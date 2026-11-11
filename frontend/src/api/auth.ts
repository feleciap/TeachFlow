export async function telegramLogin(
  initDataUnsafe: any
) {
  const response = await fetch(
    "http://localhost:8000/auth/telegram",
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        telegram_id: initDataUnsafe.user.id,
        username: initDataUnsafe.user.username,
        first_name: initDataUnsafe.user.first_name,
        last_name: initDataUnsafe.user.last_name,
      }),
    }
  );

  return response.json();
}