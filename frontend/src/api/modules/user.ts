import request from '@/api/request'

export interface UserSimple {
  userId: string
  username: string
  realName: string
}

export const getUserList = () => {
  return request.get<UserSimple[]>('/user/list') as unknown as Promise<UserSimple[]>
}
