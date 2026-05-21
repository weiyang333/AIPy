export interface OperationLogItem {
  id: string
  operatorName?: string
  operationTime?: string
  operationType?: string
  apiPath?: string
  httpMethod?: string
  apiPurpose?: string
  projectId?: string
  fileName?: string
  caseName?: string
  uploadPath?: string
  status?: 'SUCCESS' | 'FAIL' | string
  errorMessage?: string
}

export interface OperationLogQueryParams {
  pageNum: number
  pageSize: number
  operatorName?: string
  operationType?: string
  apiPath?: string
  status?: string
  startTime?: string
  endTime?: string
}

