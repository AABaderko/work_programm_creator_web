/** Реквизиты образовательной организации (раздел «Колледж»). */
export interface CollegeProfile {
  id: string
  ministry_name: string
  organization_name: string
  organization_short_name: string
  updated_at: string
}

export interface UpdateCollegeProfileRequest {
  ministry_name: string
  organization_name: string
  organization_short_name: string
}
