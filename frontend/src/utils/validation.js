export const EMAIL_DOMAIN_ERROR =
  'Please enter a valid Gmail or college email address ending in .ac.in.'

const BASIC_EMAIL_RE = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/

export function validateStudentEmail(email) {
  const cleaned = (email || '').trim().toLowerCase()
  if (!BASIC_EMAIL_RE.test(cleaned)) {
    return EMAIL_DOMAIN_ERROR
  }
  const domain = cleaned.split('@')[1]
  if (domain === 'gmail.com') {
    return ''
  }
  if (domain.endsWith('.ac.in') && domain.length > '.ac.in'.length && !domain.startsWith('.')) {
    return ''
  }
  return EMAIL_DOMAIN_ERROR
}
