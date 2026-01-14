import { eq } from "drizzle-orm";
import express from "express";

import { db } from "@db/client.ts";
import { users } from "@db/schema.ts";
import { laundromatRouter } from "./laundromat.ts";
import { machinesRouter } from "./machines.ts";
import { getUserActiveBookings, getUserBookings } from "@booking";

const PORT = 8000;

const app = express();

const authRouter = express.Router();
authRouter.use(express.json());

// GET all users
authRouter.get("/", async (req, res) => {
    try {
        const allUsers = await db.select().from(users);
        res.json(allUsers);
    } catch (_error) {
        res.status(500).json({ error: "Failed to fetch users" });
    }
});

// POST create new user
authRouter.post("/", async (req, res) => {
    try {
        const { name, email, isAdmin } = req.body;

        if (!name || !email) {
            return res.status(400).json({ error: "Missing or invalid fields" });
        }

        const result = await db.insert(users).values({
            name,
            email,
            isAdmin: isAdmin ?? false,
        }).$returningId();

        // Fetch the created user
        const newUser = await db.select().from(users).where(
            eq(users.id, result[0].id),
        );

        res.status(201).json(newUser[0]);
    } catch (_error) {
        res.status(500).json({ error: "Failed to create user" });
    }
});

// GET user by id
authRouter.get("/:id", async (req, res) => {
    try {
        const id = parseInt(req.params.id);
        const user = await db.select().from(users).where(eq(users.id, id));

        if (user.length === 0) {
            return res.status(404).json({ error: "User not found" });
        }

        res.json(user[0]);
    } catch (_error) {
        res.status(500).json({ error: "Failed to fetch user" });
    }
});

// PUT update user
authRouter.put("/:id", async (req, res) => {
    try {
        const id = parseInt(req.params.id);
        const { name, email, isAdmin } = req.body;

        await db.update(users)
            .set({ name, email, isAdmin })
            .where(eq(users.id, id));

        // Fetch the updated user to return it
        const updatedUser = await db.select().from(users).where(
            eq(users.id, id),
        );

        if (updatedUser.length === 0) {
            return res.status(404).json({ error: "User not found" });
        }

        res.json(updatedUser[0]);
    } catch (_error) {
        res.status(500).json({ error: "Failed to update user" });
    }
});

// DELETE user
authRouter.delete("/:id", async (req, res) => {
    try {
        const id = parseInt(req.params.id);

        // Fetch user before deleting
        const userToDelete = await db.select().from(users).where(
            eq(users.id, id),
        );

        if (userToDelete.length === 0) {
            return res.status(404).json({ error: "User not found" });
        }

        await db.delete(users).where(eq(users.id, id));

        res.json(userToDelete[0]);
    } catch (_error) {
        res.status(500).json({ error: "Failed to delete user" });
    }
});

// GET user's bookings
authRouter.get("/:id/bookings", async (req, res) => {
    try {
        const id = parseInt(req.params.id);
        const user = await db.select().from(users).where(eq(users.id, id));

        if (user.length === 0) {
            return res.status(404).json({ error: "User not found" });
        }

        res.json(await getUserBookings(user[0]));
    } catch (_error) {
        res.status(500).json({
            error: "Failed to fetch user's bookings",
        });
    }
});

// GET active booking for user
authRouter.get("/:id/bookings/active", async (req, res) => {
    try {
        const id = parseInt(req.params.id);
        const user = await db.select().from(users).where(eq(users.id, id));

        if (user.length === 0) {
            return res.status(404).json({ error: "User not found" });
        }

        res.json(await getUserActiveBookings(user[0]));
    } catch (_error) {
        res.status(500).json({
            error: "Failed to fetch user's active bookings",
        });
    }
});

app.use("/api/users", authRouter);
app.use("/api/laundromats", laundromatRouter);
app.use("/api/machines", machinesRouter);

app.listen(PORT);
console.log(`Auth service running at http://localhost:${PORT}/api`);
