FROM node:20-slim

WORKDIR /frontend

COPY package.json ./

RUN npm install

COPY . .

EXPOSE 3000

# Next.js development server
CMD ["npm", "run", "dev"]
