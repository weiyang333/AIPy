import http from '@/api/request'
import type {
  CaseDetail,
  CaseImportResult,
  CaseListItem,
  CaseListParams,
  XmindUploadResult,
} from '@/api/types/case'

enum Api {
  CaseList = '/case/list',
  CreateCase = '/case/create',
  CaseDetail = '/case',
  CaseUpdate = '/case/update',
  CaseImportTemplate = '/case/import/template',
  CaseImport = '/case/import',
  UploadXmind = '/case/upload/xmind',
}

export const getCaseList = (params: CaseListParams) => {
  return http.get<{
    total: number
    list: CaseListItem[]
    pageNum: number
    pageSize: number
    pages: number
  }>(Api.CaseList, { params }) as unknown as Promise<{
    total: number
    list: CaseListItem[]
    pageNum: number
    pageSize: number
    pages: number
  }>
}

export const createCase = (data: {
  projectId: string
  caseName: string
  caseCode: string
  folderPath?: string
  folderId?: string
  /** 后端创建接口字段已调整为 mdContent（原 mindMapJson / xmindJson） */
  mdContent?: string
  caseLevel?: number
}) => {
  return http.post<string>(Api.CreateCase, {
    projectId: data.projectId,
    caseName: data.caseName,
    caseCode: data.caseCode,
    folderPath: data.folderPath ?? '/',
    folderId: data.folderId ? data.folderId.replace(/^f-/, '') : undefined,
    mdContent: data.mdContent,
    caseLevel: data.caseLevel,
  }) as unknown as Promise<string>
}

export const getCaseDetail = (caseId: string) => {
  return http.get<CaseDetail>(`${Api.CaseDetail}/${caseId}`) as unknown as Promise<CaseDetail>
}

export const updateCase = (data: { caseId: string; caseName?: string; mindMapJson?: string }) => {
  return http.put<void>(Api.CaseUpdate, {
    caseId: data.caseId,
    caseName: data.caseName,
    mindMapJson: data.mindMapJson,
  })
}

export const deleteCase = (caseId: string) => {
  return http.delete<void>(`${Api.CaseDetail}/${caseId}`)
}

export const downloadCaseImportTemplate = () => {
  return http.get<Blob>(Api.CaseImportTemplate, { responseType: 'blob' }) as unknown as Promise<Blob>
}

export const batchImportCase = (data: FormData) => {
  return http.post<CaseImportResult>(Api.CaseImport, data) as unknown as Promise<CaseImportResult>
}

export const uploadXmindCase = (data: FormData) => {
  return http.post<XmindUploadResult>(Api.UploadXmind, data) as unknown as Promise<XmindUploadResult>
}
