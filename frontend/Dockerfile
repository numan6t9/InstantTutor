FROM node:24-bookworm-slim
WORKDIR /srv
RUN npm install --global pnpm@11.25.0
COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY . .
ARG API_ORIGIN
ENV API_ORIGIN=$API_ORIGIN NEXT_TELEMETRY_DISABLED=1
RUN pnpm build && chown -R node:node .next
USER node
CMD ["pnpm","start"]
