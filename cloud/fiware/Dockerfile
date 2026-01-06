FROM denoland/deno:2.5.6

WORKDIR /app

COPY . .

RUN deno cache fiware/main.ts

EXPOSE 8100

CMD ["deno", "run", "--allow-net", "--allow-env", "--env-file=.env", "fiware/main.ts"]
