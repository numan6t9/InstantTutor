const standard = {
  experimental: { useTypeScriptCli: false },
  devIndicators: false,
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination:
          (process.env.API_ORIGIN || "http://127.0.0.1:8000") + "/api/:path*",
      },
    ];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "no-referrer" },
          { key: "X-Content-Type-Options", value: "nosniff" },
        ],
      },
    ];
  },
};

export default process.env.STATIC_STAGING === "1"
  ? {
      output: "export",
      trailingSlash: true,
      images: { unoptimized: true },
      distDir: "static-build",
      experimental: standard.experimental,
    }
  : standard;
