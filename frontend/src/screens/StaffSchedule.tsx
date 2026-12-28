import { useState } from 'react'
import { ScheduleScreen } from './ScheduleScreen'
import { SlotsScreen } from './SlotsScreen'

/** Расписание учителя: календарь, а из него «Настроить неделю». Отдельного раздела «Время» больше нет. */
export function StaffSchedule() {
  const [setup, setSetup] = useState(false)

  return (
    <>
      <div className="backbar">
        <button className="button-quiet" type="button" onClick={() => setSetup(!setup)}>
          {setup ? '← Вернуться к календарю' : '⚙ Настроить неделю и разовые занятия'}
        </button>
      </div>
      {setup ? <SlotsScreen /> : <ScheduleScreen />}
    </>
  )
}
