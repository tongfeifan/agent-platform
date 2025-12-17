/** @type {import('orval').OrvalConfig} */
module.exports = {
  management: {
    input: {
      target: './docs/management-service/openapi.json',
    },
    output: {
      mode: 'tags-split',
      target: 'apps/frontend/src/api/management',
      schemas: 'apps/frontend/src/api/management/types',
      client: 'react-query',
      mock: false,
      override: {
        query: {
          useQuery: true,
          useInfinite: false,
          useInfiniteQueryParam: 'limit',
        },
        mutator: {
          path: 'apps/frontend/src/api/mutator.ts',
          name: 'customInstance',
        },
      },
    },
  },
  runtime: {
    input: {
      target: './docs/runtime-service/openapi.json',
    },
    output: {
      mode: 'tags-split',
      target: 'apps/frontend/src/api/runtime',
      schemas: 'apps/frontend/src/api/runtime/types',
      client: 'react-query',
      mock: false,
      override: {
        query: {
          useQuery: true,
          useInfinite: false,
          useInfiniteQueryParam: 'limit',
        },
        mutator: {
          path: 'apps/frontend/src/api/mutator.ts',
          name: 'customInstance',
        },
      },
    },
  },
};

