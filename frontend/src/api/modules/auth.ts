import request from '@/api/request'

export interface LoginBody {
  username: string
  password: string
}

export interface LoginData {
  token: string
  refreshToken: string
  expiresIn: number
  userInfo: {
    userId: string
    username: string
    realName: string
    roles: string[]
    permissions: string[]
  }
}

export const login = (data: LoginBody) => {
  return request.post<LoginData>('/auth/login', data) as unknown as Promise<LoginData>
}

export interface RegisterBody {
  username: string
  password: string
  realName?: string
}

export const register = (data: RegisterBody) => {
  return request.post<LoginData>('/auth/register', data) as unknown as Promise<LoginData>
}

export const logout = () => {
  return request.post<void>('/auth/logout')
}
