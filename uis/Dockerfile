FROM node:22-alpine

WORKDIR /workspace

COPY website/package.json website/package-lock.json ./uis/website/
RUN npm --prefix /workspace/uis/website ci

COPY backoffice/package.json backoffice/package-lock.json ./uis/backoffice/
RUN npm --prefix /workspace/uis/backoffice ci

COPY start.sh /usr/local/bin/healthcore-ui-start
RUN chmod +x /usr/local/bin/healthcore-ui-start

EXPOSE 3000 3001

CMD ["/usr/local/bin/healthcore-ui-start"]
