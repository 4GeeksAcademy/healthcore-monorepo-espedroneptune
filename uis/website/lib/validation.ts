import type { ApplicationFormData, ValidationError } from '@/types/application';

export const validateApplicationForm = (data: Partial<ApplicationFormData>): ValidationError[] => {
  const errors: ValidationError[] = [];

  if (!data.firstName?.trim()) {
    errors.push({ field: 'firstName', message: 'First name is required' });
  }

  if (!data.lastName?.trim()) {
    errors.push({ field: 'lastName', message: 'Last name is required' });
  }

  if (!data.email?.trim()) {
    errors.push({ field: 'email', message: 'Email is required' });
  } else if (!isValidEmail(data.email)) {
    errors.push({ field: 'email', message: 'Please enter a valid email address' });
  }

  if (!data.phone?.trim()) {
    errors.push({ field: 'phone', message: 'Phone number is required' });
  } else if (!isValidPhone(data.phone)) {
    errors.push({ field: 'phone', message: 'Please enter a valid phone number' });
  }

  if (!data.position?.trim()) {
    errors.push({ field: 'position', message: 'Position is required' });
  }

  if (!data.experience?.trim()) {
    errors.push({ field: 'experience', message: 'Years of experience is required' });
  }

  if (!data.education?.trim()) {
    errors.push({ field: 'education', message: 'Education level is required' });
  }

  if (!data.cover_letter?.trim()) {
    errors.push({ field: 'cover_letter', message: 'Cover letter is required' });
  } else if (data.cover_letter.length < 50) {
    errors.push({ field: 'cover_letter', message: 'Cover letter must be at least 50 characters' });
  }

  return errors;
};

const isValidEmail = (email: string): boolean => {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email);
};

const isValidPhone = (phone: string): boolean => {
  const phoneRegex = /^[\d\s\-\+\(\)]{10,}$/;
  const digits = phone.replace(/\D/g, '');
  return digits.length >= 10 && phoneRegex.test(phone);
};
