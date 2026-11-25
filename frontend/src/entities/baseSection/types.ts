/** Постоянный справочник базовых разделов учебного плана. */
export interface BaseSection {
  id: number
  name: string
  code: string
  parent_id: number | null
}

export interface CreateBaseSectionRequest {
  id: number
  name: string
  code: string
  parent_id?: number | null
}

export interface UpdateBaseSectionRequest {
  name?: string
  code?: string
  parent_id?: number | null
}
