FROM node:24-bookworm-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202 AS build
WORKDIR /repo/apps/frontend
ENV NEXT_TELEMETRY_DISABLED=1
COPY apps/frontend/package*.json ./
ARG NPM_REGISTRY=https://registry.yarnpkg.com
RUN --mount=type=cache,target=/root/.npm npm ci --registry="$NPM_REGISTRY" --replace-registry-host=always --ignore-scripts --no-fund --no-audit
COPY packages/api-contracts /repo/packages/api-contracts
COPY apps/frontend/*.mjs apps/frontend/tsconfig.json ./
COPY apps/frontend/src src
RUN npm run build

FROM node:24-bookworm-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202
ENV NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0
WORKDIR /app
COPY --from=build --chown=node:node /repo/apps/frontend/.next/standalone ./
COPY --from=build --chown=node:node /repo/apps/frontend/.next/static ./.next/static
USER node
CMD ["node","server.js"]
