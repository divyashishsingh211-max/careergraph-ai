# Build the React bundle, then serve it from nginx with an /api reverse proxy.
#
# Build from the frontend/ directory:
#   docker build -t careergraph-frontend .

FROM node:22-alpine AS build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80
