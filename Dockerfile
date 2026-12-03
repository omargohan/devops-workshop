# build: compile the Vue app
FROM node:22-alpine AS web
WORKDIR /app
COPY app/package*.json ./
RUN npm ci
COPY app/ .
RUN npm run build

# build: install API production dependencies only
FROM node:22-alpine AS build
WORKDIR /app
COPY api/package*.json ./
RUN npm ci --omit=dev

# run: minimal image, non-root user
FROM node:22-alpine
# apk upgrade clears base-image CVEs
RUN apk upgrade --no-cache
# npm ships ~11 known HIGH/CRIT CVEs (bundled deps); the container never runs
# npm, so drop it (ponytail: if we ever `npm *` at runtime, add npm back)
RUN rm -rf /usr/local/lib/node_modules/npm
RUN mkdir -p /app/data && chown node:node /app/data
USER node
WORKDIR /app
COPY --from=build /app/node_modules ./node_modules
COPY api/ .
# express serves the Vue build from here
COPY --from=web /app/dist ./public

ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}
ENV NODE_ENV=production
EXPOSE 3000
HEALTHCHECK CMD wget -qO- http://localhost:3000/api/health || exit 1
CMD ["node", "index.js"]
