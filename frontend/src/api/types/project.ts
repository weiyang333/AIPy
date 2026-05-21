export interface ProjectListItem {
  projectId: string
  projectName: string
  projectCode: string
  projectDesc: string
  maintainerList: { userId: string; realName: string }[]
  status: number
  createTime: string
}

export interface ProjectListParams {
  pageNum: number
  pageSize: number
  projectName?: string
  maintainerId?: string
  status?: number
  startTime?: string
  endTime?: string
}

export interface CreateProjectParams {
  projectName: string
  projectDesc?: string
  maintainerIdList: string[]
}

export interface UpdateProjectParams {
  projectId: string
  projectName: string
  projectDesc?: string
  maintainerIdList: string[]
}
