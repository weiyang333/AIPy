import request from '@/api/request'
import type { TreeNode } from '@/api/types/case'

export const getFolderTree = (projectId: string) => {
  return request.get<TreeNode[]>('/folder/tree', { params: { projectId } }) as unknown as Promise<TreeNode[]>
}

export const createFolder = (data: { projectId: string; parentId?: string; folderName: string }) => {
  return request.post<string>('/folder/create', {
    projectId: data.projectId,
    parentId: data.parentId ? data.parentId.replace(/^f-/, '') : undefined,
    folderName: data.folderName,
  }) as unknown as Promise<string>
}

export const renameFolder = (folderId: string, folderName: string) => {
  const id = folderId.replace(/^f-/, '')
  return request.put<void>(`/folder/${id}`, { folderName })
}

export const deleteFolder = (folderId: string) => {
  const id = folderId.replace(/^f-/, '')
  return request.delete<void>(`/folder/${id}`)
}
