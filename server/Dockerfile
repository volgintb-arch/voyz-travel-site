# Собирать из корня репозитория: docker build -f server/Dockerfile -t voyz-tours .
FROM node:22-alpine
WORKDIR /app
COPY server/server.js ./
COPY index.html 404.html favicon.ico favicon.svg robots.txt sitemap.xml site.webmanifest ./public/
COPY assets ./public/assets
COPY app ./public/app
COPY en ./public/en
COPY privacy ./public/privacy
COPY tours ./public/tours
USER node
EXPOSE 3000
CMD ["node", "server.js"]
