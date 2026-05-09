FROM node:18-alpine

WORKDIR /app

COPY FE/package*.json ./FE/

WORKDIR /app/FE
RUN npm install

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
