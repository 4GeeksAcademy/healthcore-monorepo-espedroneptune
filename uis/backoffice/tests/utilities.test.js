const {
  filterAppointmentsByStatus,
  groupClaimsBy,
  filterClaims,
  sortAppointmentsByDate,
  sortClaimsById,
} = require('../../../src/utils/collections.ts');
const { findClaimById, findClinicianById, binarySearchClaimById } = require('../../../src/utils/search.ts');
const {
  calculateDenialRate,
  calculateNoShowCost,
  denialRateByLocation,
  denialRateByPayer,
  flagHighDenialPayers,
  flagHighNoShowLocations,
  generateCMEReport,
  getCliniciansAtRisk,
  getCliniciansWithExpiringLicences,
  noShowRateByLocation,
} = require('../../../src/utils/transformations.ts');
const {
  isDenialRateAboveThreshold,
  isNoShowRateAboveThreshold,
  validateClaim,
  validateClinician,
} = require('../../../src/utils/validations.ts');

const claims = [
  {
    claimId: 'CLM-002',
    payerName: 'North Health',
    locationId: 'US-TX-01',
    serviceType: 'consultation',
    status: 'denied',
    submissionDate: '2026-01-10',
    claimAmount: 125,
    patientId: 'HC-Ab1234',
    denialReason: 'Missing document',
  },
  {
    claimId: 'CLM-001',
    payerName: 'North Health',
    locationId: 'US-TX-01',
    serviceType: 'consultation',
    status: 'paid',
    submissionDate: '2026-01-11',
    claimAmount: 80,
    patientId: 'HC-Zx9876',
  },
];

describe('claim collections and search', () => {
  test('filters matching claims and sorts without mutating the source', () => {
    expect(filterClaims(claims, { status: 'denied' })).toEqual([claims[0]]);
    expect(sortClaimsById(claims, 'asc').map(({ claimId }) => claimId)).toEqual(['CLM-001', 'CLM-002']);
    expect(claims[0].claimId).toBe('CLM-002');
  });

  test('returns no claims for an unmatched filter or search', () => {
    expect(filterClaims(claims, { locationId: 'unknown' })).toEqual([]);
    expect(findClaimById(claims, 'missing')).toBeNull();
    expect(binarySearchClaimById(sortClaimsById(claims, 'asc'), 'missing')).toBe(-1);
  });

  test('finds claims by exact identifier and by binary search', () => {
    expect(findClaimById(claims, 'CLM-002')).toBe(claims[0]);
    expect(binarySearchClaimById(sortClaimsById(claims, 'asc'), 'CLM-002')).toBe(1);
  });

  test('groups claims and filters and sorts appointments', () => {
    const appointments = [
      { appointmentId: 'A2', clinicianId: 'C1', locationId: 'US-TX-01', status: 'no_show', scheduledDate: '2026-01-11' },
      { appointmentId: 'A1', clinicianId: 'C1', locationId: 'US-TX-01', status: 'completed', scheduledDate: '2026-01-10' },
    ];
    expect(filterAppointmentsByStatus(appointments, ['completed'])).toEqual([appointments[1]]);
    expect(sortAppointmentsByDate(appointments, 'asc').map(({ appointmentId }) => appointmentId)).toEqual(['A1', 'A2']);
    expect(groupClaimsBy(claims, 'status')).toEqual({ denied: [claims[0]], paid: [claims[1]] });
    expect(sortClaimsById(claims, 'desc').map(({ claimId }) => claimId)).toEqual(['CLM-002', 'CLM-001']);
  });

  test('searches clinicians and handles a binary-search match at the first index', () => {
    const clinicians = [{ clinicianId: 'C1' }];
    expect(findClinicianById(clinicians, 'C1')).toBe(clinicians[0]);
    expect(findClinicianById(clinicians, 'missing')).toBeNull();
    expect(binarySearchClaimById(sortClaimsById(claims, 'asc'), 'CLM-001')).toBe(0);
  });
});

describe('claim and operational calculations', () => {
  test('calculates a denial percentage and validates a well-formed claim', () => {
    expect(calculateDenialRate(claims)).toBe(50);
    expect(validateClaim(claims[0], ['US-TX-01'], '2026-01-12')).toEqual({ valid: true, errors: [] });
  });

  test('rejects empty rate input, invalid claim fields, and invalid dates', () => {
    expect(() => calculateDenialRate([])).toThrow('Cannot calculate a denial rate');
    const invalid = validateClaim(
      { ...claims[0], claimAmount: 0, submissionDate: '2026-02-30', locationId: 'unknown', patientId: 'bad', denialReason: '' },
      ['US-TX-01'],
      '2026-01-12',
    );
    expect(invalid.valid).toBe(false);
    expect(invalid.errors).toHaveLength(5);
    expect(isDenialRateAboveThreshold(8)).toBe(false);
    expect(isDenialRateAboveThreshold(8.01)).toBe(true);
  });

  test('includes the full seven-day window and ignores invalid fee values', () => {
    const appointments = [
      { locationId: 'US-TX-01', status: 'no_show', scheduledDate: '2026-01-05', serviceType: 'consultation' },
      { locationId: 'US-TX-01', status: 'no_show', scheduledDate: '2026-01-04', serviceType: 'consultation' },
      { locationId: 'US-TX-01', status: 'completed', scheduledDate: '2026-01-06', serviceType: 'consultation' },
      { locationId: 'US-TX-01', status: 'no_show', scheduledDate: 'invalid', serviceType: 'consultation' },
      { locationId: 'US-TX-01', status: 'no_show', scheduledDate: '2026-01-06', serviceType: 'unknown' },
    ];
    const location = { locationId: 'US-TX-01', averageConsultationFee: { consultation: 100 } };

    expect(calculateNoShowCost(appointments, location, '2026-01-11')).toBe(100);
  });

  test('summarizes payer/location rates and flags rates above thresholds', () => {
    const otherClaims = [...claims, { ...claims[0], claimId: 'CLM-003', payerName: 'West Health', locationId: 'US-CA-01' }];
    expect(denialRateByPayer(otherClaims)).toEqual({ 'North Health': 50, 'West Health': 100 });
    expect(denialRateByLocation(otherClaims)).toEqual({ 'US-TX-01': 50, 'US-CA-01': 100 });
    expect(flagHighDenialPayers(otherClaims)).toEqual(['North Health', 'West Health']);
    expect(noShowRateByLocation([])).toEqual({});
    expect(flagHighNoShowLocations([])).toEqual([]);
    expect(isNoShowRateAboveThreshold(20)).toBe(false);
    expect(isNoShowRateAboveThreshold(20.1)).toBe(true);
  });

  test('generates CME reports, identifies risk and licence windows', () => {
    const clinicians = [{
      clinicianId: 'C1', firstName: 'Ada', lastName: 'Lovelace', role: 'physician', locationId: 'US-TX-01',
      cmeYearStartDate: '2026-01-01', cmeHoursRequired: 20, cmeHoursLogged: 0, licenceExpiryDate: '2026-02-01',
    }];
    const report = generateCMEReport(clinicians, '2026-12-20')[0];
    expect(report.complianceStatus).toBe('at_risk');
    expect(report.percentComplete).toBe(0);
    expect(getCliniciansAtRisk(clinicians, '2026-12-20')).toEqual(clinicians);
    expect(getCliniciansWithExpiringLicences(clinicians, '2026-01-20', 12)).toEqual(clinicians);
    expect(getCliniciansWithExpiringLicences(clinicians, '2026-02-02', 12)).toEqual([]);
  });

  test('generates completed and overdue CME reports and zero-hour completion', () => {
    const clinicians = [
      { clinicianId: 'C2', firstName: 'Grace', lastName: 'Hopper', role: 'nurse', locationId: 'US-TX-01', cmeYearStartDate: '2025-01-01', cmeHoursRequired: 10, cmeHoursLogged: 10, licenceExpiryDate: '2026-12-31' },
      { clinicianId: 'C3', firstName: 'Katherine', lastName: 'Johnson', role: 'nurse', locationId: 'US-TX-01', cmeYearStartDate: '2025-01-01', cmeHoursRequired: 10, cmeHoursLogged: 0, licenceExpiryDate: '2026-12-31' },
      { clinicianId: 'C4', firstName: 'Dorothy', lastName: 'Vaughan', role: 'nurse', locationId: 'US-TX-01', cmeYearStartDate: '2026-01-01', cmeHoursRequired: 0, cmeHoursLogged: 0, licenceExpiryDate: '2026-12-31' },
    ];
    const reports = generateCMEReport(clinicians, '2026-02-01');
    expect(reports.map(({ complianceStatus }) => complianceStatus)).toEqual(['complete', 'overdue', 'complete']);
    expect(reports[2].percentComplete).toBe(100);
    expect(getCliniciansAtRisk(clinicians, '2026-02-01')).toEqual([clinicians[1]]);
  });
});

describe('clinician validation', () => {
  const clinician = {
    clinicianId: 'C1', firstName: 'Ada', lastName: 'Lovelace', role: 'physician', locationId: 'US-TX-01',
    cmeYearStartDate: '2026-01-01', cmeHoursRequired: 20, cmeHoursLogged: 10, licenceExpiryDate: '2026-02-01',
  };

  test('accepts valid clinician and rejects invalid values', () => {
    expect(validateClinician(clinician, '2026-01-20')).toEqual({ valid: true, errors: [] });
    const invalid = validateClinician({ ...clinician, cmeHoursRequired: -1, cmeHoursLogged: -2, role: 'intern', licenceExpiryDate: '2025-01-01' }, '2026-01-20');
    expect(invalid.valid).toBe(false);
    expect(invalid.errors).toHaveLength(4);
    expect(validateClinician({ ...clinician, licenceExpiryDate: 'bad-date' }, '2026-01-20').errors).toContain('licenceExpiryDate must be a valid ISO 8601 date.');
  });
});
