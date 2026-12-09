export interface ApplicationFormData {
  firstName: string;
  lastName: string;
  email: string;
  phone: string;
  position: string;
  experience: string;
  education: string;
  cover_letter: string;
}

export interface ValidationError {
  field: string;
  message: string;
}
