const nextJest = require('next/jest.js')
module.exports = nextJest({ dir: './' })({
  testEnvironment: 'jsdom',
  testMatch: ['<rootDir>/tests/**/*.test.{js,jsx}'],
  setupFilesAfterEnv: ['<rootDir>/tests/setup.js'],
  moduleNameMapper: { '^@/(.*)$': '<rootDir>/src/$1' },
})
