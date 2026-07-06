FROM node:18-alpine

WORKDIR /app

# Copy package files
COPY frontend/package*.json ./

# Install dependencies
RUN npm ci

# Copy app code
COPY frontend/ .

# Build app
RUN npm run build

# Use lightweight web server
RUN npm install -g serve

EXPOSE 3000

# Serve the app
CMD ["serve", "-s", "dist", "-l", "3000"]
