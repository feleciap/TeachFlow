import type {
  Invite,
  InvitePreview,
  MyRequest,
  MyStudents,
  ParentRequest,
  Student,
  StudentBrief,
  TeamMember,
  Workspace,
} from '../types'
import { api } from './client'

// --- ученики (сотрудники) ---

export const listStudents = () => api<Student[]>('/students')

export const createStudent = (data: {
  first_name: string
  last_name?: string
  birth_year?: number
  staff_note?: string
}) => api<Student>('/students', { method: 'POST', body: data })

export const archiveStudent = (id: number) =>
  api<Student>(`/students/${id}`, { method: 'PATCH', body: { archived: true } })

export const createParentInvite = (studentId: number, relation: 'parent' | 'child' = 'parent') =>
  api<Invite>(`/students/${studentId}/invites?relation=${relation}`, { method: 'POST' })

export const unlinkParent = (studentId: number, linkId: number) =>
  api<void>(`/students/${studentId}/parents/${linkId}`, { method: 'DELETE' })

export const listParentRequests = () => api<ParentRequest[]>('/parent-requests')

/** studentId = null: создать нового ученика по имени из запроса. */
export const approveParentRequest = (id: number, studentId: number | null) =>
  api<Student>(`/parent-requests/${id}/approve`, {
    method: 'POST',
    body: { student_id: studentId },
  })

export const rejectParentRequest = (id: number) =>
  api<void>(`/parent-requests/${id}/reject`, { method: 'POST' })

// --- родитель ---

export const getMyStudents = () => api<MyStudents>('/my/students')

export const requestLink = (childName: string) =>
  api<MyRequest>('/my/requests', { method: 'POST', body: { child_name: childName } })

export const cancelRequest = (id: number) => api<void>(`/my/requests/${id}`, { method: 'DELETE' })

// --- приглашения ---

export const previewInvite = (token: string) =>
  api<InvitePreview>(`/invites/${encodeURIComponent(token)}`, { auth: false })

export const acceptInvite = (token: string) =>
  api<{ kind: 'assistant' | 'parent'; student: StudentBrief | null; workspace: Workspace }>(
    `/invites/${encodeURIComponent(token)}/accept`,
    { method: 'POST' },
  )

// --- команда (учитель) ---

export const listTeam = () => api<TeamMember[]>('/team')

export const createAssistantInvite = () => api<Invite>('/team/invites', { method: 'POST' })

export const removeAssistant = (id: number) => api<void>(`/team/${id}`, { method: 'DELETE' })
