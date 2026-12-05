# Stage 1: build the static bundle. Node is only needed to produce
# the build output — it never ships in the final image.
FROM node:20-alpine AS builder

WORKDIR /build
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# Stage 2: serve the static files with nginx. Final image has no
# Node runtime, no source code, no node_modules — just static assets
# and a web server, which is both smaller and a much smaller attack
# surface than shipping the Node build environment to production.
FROM nginx:1.27-alpine
RUN apk upgrade --no-cache

COPY --from=builder /build/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 8080
