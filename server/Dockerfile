# Собирать из корня репозитория: docker build -f server/Dockerfile -t voyz-tours .
FROM node:22-alpine
WORKDIR /app
COPY server/server.js ./
# Готовые страницы: python lite/build.py
COPY new ./public
COPY 404.html favicon.ico favicon.svg robots.txt ./public/
COPY assets/social ./public/assets/social
COPY assets/og ./public/assets/og
COPY assets/icons ./public/assets/icons
USER node
EXPOSE 3000
CMD ["node", "server.js"]
