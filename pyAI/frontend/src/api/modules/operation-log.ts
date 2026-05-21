import request from '@/api/request'
import type { OperationLogItem, OperationLogQueryParams } from '@/api/types/operation-log'

enum Api {
  List = '/system/log/list',
}

export const getOperationLogList = (params: OperationLogQueryParams) => {
  return request.get<{
    total: number
    list: OperationLogItem[]
    pageNum: number
    pageSize: number
    pages: number
  }>(Api.List, { params }) as unknown as Promise<{
    total: number
    list: OperationLogItem[]
    pageNum: number
    pageSize: number
    pages: number
  }>
}

