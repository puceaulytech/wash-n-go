import { db } from "@db/client.ts";
import { usersTable } from "@db/schema.ts";
import { eq } from "drizzle-orm";

const PORT = 8000;

const ROUTES = {
    listUsers: new URLPattern({ pathname: "/api/users" }),
    createUser: new URLPattern({ pathname: "/api/users" }),
    getUser: new URLPattern({ pathname: "/api/users/:id" }),
    updateUser: new URLPattern({ pathname: "/api/users/:id" }),
    deleteUser: new URLPattern({ pathname: "/api/users/:id" }),
};

// --- UTILITIES ---
function json(body: unknown, status = 200): Response {
    return new Response(JSON.stringify(body), {
        status,
        headers: { "Content-Type": "application/json" },
    });
}

function idFromPattern(
    pattern: URLPattern,
    url: string,
): number | null {
    const m = pattern.exec(url);
    if (!m) return null;
    const idStr = m.pathname.groups.id;
    const id = Number(idStr);
    return isNaN(id) ? null : id;
}

// --- HTTP HANDLER ---
async function handler(req: Request): Promise<Response> {
    const url = req.url;

    // GET /api/users
    if (req.method === "GET" && ROUTES.listUsers.exec(url)) {
        const users = await db.select().from(usersTable);
        return json(users);
    }

    // POST /api/users
    if (req.method === "POST" && ROUTES.createUser.exec(url)) {
        const body = await req.json().catch(() => null);

        if (!body?.name || !body?.email || typeof body?.age !== "number") {
            return json({ error: "Missing or invalid fields" }, 400);
        }

        const result = await db.insert(usersTable).values(body);
        return json({ success: true, id: result[0].insertId });
    }

    // GET /api/users/:id
    if (req.method === "GET" && ROUTES.getUser.exec(url)) {
        const id = idFromPattern(ROUTES.getUser, url);
        if (id === null) return json({ error: "Invalid ID" }, 400);

        const user = await db.select().from(usersTable).where(
            eq(usersTable.id, id),
        );
        return json(user[0] ?? null);
    }

    // PUT /api/users/:id
    if (req.method === "PUT" && ROUTES.updateUser.exec(url)) {
        const id = idFromPattern(ROUTES.updateUser, url);
        if (id === null) return json({ error: "Invalid ID" }, 400);

        const body = await req.json().catch(() => null);
        if (!body) return json({ error: "Invalid JSON" }, 400);

        await db.update(usersTable).set(body).where(eq(usersTable.id, id));
        return json({ success: true });
    }

    // DELETE /api/users/:id
    if (req.method === "DELETE" && ROUTES.deleteUser.exec(url)) {
        const id = idFromPattern(ROUTES.deleteUser, url);
        if (id === null) return json({ error: "Invalid ID" }, 400);

        await db.delete(usersTable).where(eq(usersTable.id, id));
        return json({ success: true });
    }

    return json({ error: "Not found" }, 404);
}

console.log(`Auth service running at http://localhost:${PORT}/api`);
Deno.serve({ port: PORT }, handler);
