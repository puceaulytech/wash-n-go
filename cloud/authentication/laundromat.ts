import { db } from "@db/client.ts";
import { laundromats, machines } from "@db/schema.ts";
import { eq } from "drizzle-orm";
import { json, Router } from "express";
import { getAvailablesMachines } from "@booking";

export const laundromatRouter = Router();
laundromatRouter.use(json());

laundromatRouter.get("/", async (_req, res) => {
    try {
        const allLaundromats = await db.select().from(laundromats);
        res.json(allLaundromats);
    } catch (_error) {
        res.status(500).json({ error: "Failed to fetch laundromats" });
    }
});

laundromatRouter.post("/", async (req, res) => {
    try {
        const { name, address } = req.body;

        if (!name || !address) {
            return res.status(400).json({ error: "Missing or invalid fields" });
        }

        const result = await db.insert(laundromats).values({
            name,
            address,
        }).$returningId();

        const newLaundromat = await db.select().from(laundromats).where(
            eq(laundromats.id, result[0].id),
        );

        res.status(201).json(newLaundromat[0]);
    } catch (_error) {
        res.status(500).json({ error: "Failed to create laundromat" });
    }
});

laundromatRouter.get("/:id", async (req, res) => {
    try {
        const id = parseInt(req.params.id);
        const laundromat = await db.select().from(laundromats).where(
            eq(laundromats.id, id),
        );

        if (laundromat.length === 0) {
            return res.status(404).json({ error: "Laundromat not found" });
        }

        // Get machines for this laundromat
        const machineList = await db
            .select()
            .from(machines)
            .where(eq(machines.laundromatId, id));

        res.json({
            ...laundromat[0],
            machines: machineList,
        });
    } catch (_error) {
        res.status(500).json({ error: "Failed to fetch laundromat" });
    }
});

laundromatRouter.put("/:id", async (req, res) => {
    try {
        const id = parseInt(req.params.id);
        const { name, address } = req.body;

        await db.update(laundromats)
            .set({ name, address })
            .where(eq(laundromats.id, id));

        const updatedLaundromat = await db.select().from(laundromats).where(
            eq(laundromats.id, id),
        );

        if (updatedLaundromat.length === 0) {
            return res.status(404).json({ error: "Laundromat not found" });
        }

        res.json(updatedLaundromat[0]);
    } catch (_error) {
        res.status(500).json({ error: "Failed to update laundromat" });
    }
});

laundromatRouter.delete("/:id", async (req, res) => {
    try {
        const id = parseInt(req.params.id);

        const laundromatToDelete = await db.select().from(laundromats).where(
            eq(laundromats.id, id),
        );

        if (laundromatToDelete.length === 0) {
            return res.status(404).json({ error: "Laundromat not found" });
        }

        await db.delete(laundromats).where(eq(laundromats.id, id));

        res.json(laundromatToDelete[0]);
    } catch (_error) {
        res.status(500).json({ error: "Failed to delete laundromat" });
    }
});

laundromatRouter.get("/:id/machines/available", async (req, res) => {
    try {
        const id = parseInt(req.params.id);
        const laundromat = await db.select().from(laundromats).where(
            eq(laundromats.id, id),
        );

        if (laundromat.length === 0) {
            return res.status(404).json({ error: "Laundromat not found" });
        }

        const machineList = await getAvailablesMachines(laundromat[0]);

        res.json({
            machines: machineList,
        });
    } catch (_error) {
        res.status(500).json({
            error: "Failed to fetch available machines for laundromat",
        });
    }
});
