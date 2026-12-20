FROM node:20-alpine AS build

WORKDIR /app

COPY package.json .npmrc ./
RUN npm install --ignore-scripts && \
    mkdir -p node_modules/lovable-tagger/node_modules && \
    cp -r node_modules/esbuild node_modules/lovable-tagger/node_modules/

COPY . .

ARG VITE_API_URL=/api/v1
ENV VITE_API_URL=$VITE_API_URL

RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
