FROM node:18-alpine
WORKDIR /usr/src
COPY package.json /usr/src/
COPY . /usr/src
RUN npm install
RUN npm run build
ENV NODE_ENV=production
ENV DEBUG=false
EXPOSE 3000
ENTRYPOINT ['node']
CMD ['server.js']