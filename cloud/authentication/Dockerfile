FROM denoland/deno:2.5.6

WORKDIR /app

COPY . .

RUN deno cache authentication/main.ts

EXPOSE 8000

CMD ["deno", "run", "--allow-net", "--allow-env", "--env-file=.env", "authentication/main.ts"]
