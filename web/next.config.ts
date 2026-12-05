import type { NextConfig } from 'next';

const fastApiOrigin = process.env.FASTAPI_ORIGIN || 'http://127.0.0.1:8000';

const nextConfig: NextConfig = {
  experimental: {
    agentFeedback: true,
  },
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      '*.css': {
        loaders: ['@tailwindcss/turbopack'],
        as: '*.css',
      },
    },
  },
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: `${fastApiOrigin}/:path*`,
      },
    ];
  },
};

export default nextConfig;
