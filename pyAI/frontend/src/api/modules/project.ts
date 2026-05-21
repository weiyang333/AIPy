import request from '@/api/request'
import type {
  CreateProjectParams,
  ProjectListItem,
  ProjectListParams,
  UpdateProjectParams,
} from '@/api/types/project'

enum Api {
  ProjectList = '/project/list',
  CreateProject = '/project/create',
  UpdateProject = '/project/update',
  DeleteProject = '/project/delete',
  ProjectDetail = '/project',
}

export const getProjectList = (params: ProjectListParams) => {
  return request.get<{
    total: number
    list: ProjectListItem[]
    pageNum: number
    pageSize: number
    pages: number
  }>(Api.ProjectList, { params }) as unknown as Promise<{
    total: number
    list: ProjectListItem[]
    pageNum: number
    pageSize: number
    pages: number
  }>
}

export const createProject = (data: CreateProjectParams) => {
  return request.post<string>(Api.CreateProject, {
    ...data,
    maintainerIdList: data.maintainerIdList,
  }) as unknown as Promise<string>
}

export const updateProject = (data: UpdateProjectParams) => {
  return request.put<void>(Api.UpdateProject, {
    ...data,
    maintainerIdList: data.maintainerIdList,
  })
}

export const deleteProject = (projectId: string) => {
  return request.delete<void>(`${Api.DeleteProject}/${projectId}`)
}

export const getProjectDetail = (projectId: string) => {
  return request.get<ProjectListItem>(`${Api.ProjectDetail}/${projectId}`) as unknown as Promise<ProjectListItem>
}
