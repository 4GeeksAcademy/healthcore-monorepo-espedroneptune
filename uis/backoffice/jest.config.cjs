module.exports = {
  rootDir: '../..',
  testEnvironment: 'node',
  roots: ['<rootDir>/uis/backoffice/tests'],
  testMatch: ['**/*.test.js'],
  collectCoverageFrom: ['<rootDir>/src/utils/{collections,search,transformations,validations}.ts'],
  coverageDirectory: '<rootDir>/uis/backoffice/coverage',
  coverageReporters: ['text', 'lcov'],
  transform: {
    '^.+\\.ts$': ['ts-jest', { tsconfig: { module: 'CommonJS', target: 'ES2020', strict: true } }],
  },
};
