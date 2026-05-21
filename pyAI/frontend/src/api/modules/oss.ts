import request from '@/api/request'

export interface OssUploadResult {
  url: string
}

export function uploadOss(file: File) {
  const fd = new FormData()
  fd.append('file', file)
  return request.post<OssUploadResult>('/oss/upload', fd, {
    timeout: 120000,
  }) as unknown as Promise<OssUploadResult>
}

/** 删除已上传 OSS 对象（url 为上传接口返回的公网地址） */
export function deleteOssByUrl(url: string) {
  return request.delete<void>('/oss/delete', {
    params: { url },
  }) as unknown as Promise<void>
}
