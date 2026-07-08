# syntax=docker/dockerfile:1.7
FROM node:20-bookworm-slim AS base

WORKDIR /app

# Install deps first for better layer caching.
COPY package.json package-lock.json* ./
RUN npm install --no-audit --no-fund

# Copy the rest of the app source.
COPY . .

EXPOSE 5173

# Dev server with host binding so it is reachable from the host via compose.
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
