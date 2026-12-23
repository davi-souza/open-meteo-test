FROM node:22-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install -g npm@11.21.3 && npm ci
COPY . .
CMD ["npm", "run", "dev"]
