export interface CaseListItem {
  caseId: string
  projectId: string
  caseName: string
  caseCode: string
  caseLevel: number
  caseStatus: number
  createTime: string
  folderPath: string
}

export interface CaseListParams {
  pageNum: number
  pageSize: number
  projectId: string
  caseName?: string
  caseLevel?: number
  caseStatus?: number
  folderPath?: string
}

export interface CaseDetail {
  caseId: string
  projectId: string
  caseName: string
  caseCode: string
  caseLevel: number
  caseStatus: number
  folderPath: string
  mindMapJson: string
  createTime: string
  updateTime: string
}

export interface TreeNode {
  id: string
  label: string
  type: 'folder' | 'file'
  children?: TreeNode[]
  parentId?: string
  path: string
  caseId?: string
}

export interface CaseImportFailDetail {
  row: number
  reason: string
}

export interface CaseImportResult {
  successCount: number
  failCount: number
  failDetails: CaseImportFailDetail[]
}

export interface XmindUploadResult {
  url: string
  projectId: string
  folderId?: string | null
  folderPath: string
  originalFileName: string
  caseId: string
  caseCode: string
  caseName: string
}
