import { eq } from "drizzle-orm";
import { json, Router } from "express";

import { db } from "@db/client.ts";
import { laundromats, machines } from "@db/schema.ts";
import { Machine, NewMachine } from "@db/types.ts";
import { isMachineAvailable } from "@booking";
import { registerDevice } from "@fiware";

export const machinesRouter = Router();
machinesRouter.use(json());

machinesRouter.get("/", async (_req, res) => {
    try {
        const allMachines = await db.select().from(machines);
        res.json(allMachines);
    } catch (_error) {
        res.status(500).json({ error: "Failed to fetch machines" });
    }
});

machinesRouter.post("/", async (req, res) => {
    try {
        const { type, laundromatId, cyclePrice }: NewMachine = req.body;

        if (
            !type || !laundromatId || !cyclePrice ||
            Math.abs(cyclePrice) >= 1000
        ) {
            return res.status(400).json({ error: "Missing or invalid fields" });
        }

        // Verify laundromat exists
        const laundromat = await db
            .select()
            .from(laundromats)
            .where(eq(laundromats.id, laundromatId));

        if (laundromat.length === 0) {
            return res.status(404).json({ error: "Laundromat not found" });
        }

        const result = await db
            .insert(machines)
            .values({
                type,
                laundromatId,
                cyclePrice,
            })
            .$returningId();

        const newMachine = (await db
            .select()
            .from(machines)
            .where(eq(machines.id, result[0].id)))[0];

        // FIWARE stuff
        await registerDevice(laundromat[0], newMachine).then(
            () =>
                db.update(machines)
                    .set({ fiwareRegistered: true })
                    .where(eq(machines.id, newMachine.id)),
        ).then(() => newMachine.fiwareRegistered = true).catch();

        res.status(201).json(newMachine);
    } catch (_error) {
        res.status(500).json({ error: "Failed to create machine" });
    }
});

machinesRouter.get("/:id", async (req, res) => {
    try {
        const id = parseInt(req.params.id);

        const machine = await db
            .select()
            .from(machines)
            .where(eq(machines.id, id));

        if (machine.length === 0) {
            return res.status(404).json({ error: "Machine not found" });
        }

        res.json(machine[0]);
    } catch (_error) {
        res.status(500).json({ error: "Failed to fetch machine" });
    }
});

machinesRouter.put("/:id", async (req, res) => {
    try {
        const id = parseInt(req.params.id);
        const { type, laundromatId, cyclePrice }: NewMachine = req.body;

        // If laundromatId provided, verify it exists
        if (laundromatId !== undefined) {
            const laundromat = await db
                .select()
                .from(laundromats)
                .where(eq(laundromats.id, laundromatId));

            if (laundromat.length === 0) {
                return res.status(404).json({ error: "Laundromat not found" });
            }
        }

        if (cyclePrice !== undefined && Math.abs(cyclePrice) >= 1000) {
            return res.status(400).json({ error: "cyclePrice is not valid" });
        }

        await db
            .update(machines)
            .set({ type, laundromatId })
            .where(eq(machines.id, id));

        const updatedMachine = await db
            .select()
            .from(machines)
            .where(eq(machines.id, id));

        if (updatedMachine.length === 0) {
            return res.status(404).json({ error: "Machine not found" });
        }

        res.json(updatedMachine[0]);
    } catch (_error) {
        res.status(500).json({ error: "Failed to update machine" });
    }
});

machinesRouter.delete("/:id", async (req, res) => {
    try {
        const id = parseInt(req.params.id);

        const machineToDelete = await db
            .select()
            .from(machines)
            .where(eq(machines.id, id));

        if (machineToDelete.length === 0) {
            return res.status(404).json({ error: "Machine not found" });
        }

        await db.delete(machines).where(eq(machines.id, id));

        res.json(machineToDelete[0]);
    } catch (_error) {
        res.status(500).json({ error: "Failed to delete machine" });
    }
});

// GET machine availability
machinesRouter.get("/:id/availability", async (req, res) => {
    try {
        const id = parseInt(req.params.id);

        const machineList: Machine[] = await db
            .select()
            .from(machines)
            .where(eq(machines.id, id));

        if (machineList.length === 0) {
            return res.status(404).json({ error: "Machine not found" });
        }

        res.json({
            available: await isMachineAvailable(machineList[0]),
        });
    } catch (error) {
        console.error(error);
        res.status(500).json({ error: "Failed to fetch machine availability" });
    }
});
