import { and, eq, getTableColumns, gte, lt } from "drizzle-orm";
import { json, Router } from "express";

import { db } from "@db/client.ts";
import { bookings, laundromats, machines } from "@db/schema.ts";
import { Booking, Machine } from "@db/types.ts";
import { getAvailablesMachines } from "@booking";
import { createSubscription, registerServiceGroup } from "@fiware";

export const laundromatRouter = Router();
laundromatRouter.use(json());

laundromatRouter.get("/", async (_req, res) => {
    try {
        const { apiKey: _, ...columns } = getTableColumns(laundromats);
        const allLaundromats = await db.select(columns).from(laundromats);
        res.json(allLaundromats);
    } catch (_error) {
        res.status(500).json({ error: "Failed to fetch laundromats" });
    }
});

laundromatRouter.post("/", async (req, res) => {
    try {
        const { name, address, apiKey } = req.body;

        if (!name || !address || !apiKey) {
            return res.status(400).json({ error: "Missing or invalid fields" });
        }

        const result = await db.insert(laundromats).values({
            name,
            address,
            apiKey,
        }).$returningId();

        const newLaundromat = (await db.select().from(laundromats).where(
            eq(laundromats.id, result[0].id),
        ))[0];

        // FIWARE stuff
        await registerServiceGroup(newLaundromat).then(
            () =>
                db.update(laundromats)
                    .set({ fiwareRegistered: true })
                    .where(eq(laundromats.id, newLaundromat.id)),
        ).then(() => newLaundromat.fiwareRegistered = true).catch();

        await createSubscription(newLaundromat).catch((error) =>
            console.log(error)
        );

        res.status(201).json(newLaundromat);
    } catch (_error) {
        res.status(500).json({ error: "Failed to create laundromat" });
    }
});

laundromatRouter.get("/:id", async (req, res) => {
    try {
        const id = parseInt(req.params.id);

        const { apiKey: _, ...columns } = getTableColumns(laundromats);
        const laundromat = await db.select(columns).from(laundromats).where(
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

        const { apiKey: _, ...columns } = getTableColumns(laundromats);
        const laundromatToDelete = await db.select(columns).from(laundromats)
            .where(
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

laundromatRouter.get("/:id/machines/available/:day", async (req, res) => {
    try {
        const id = parseInt(req.params.id);
        const day = req.params.day;

        // Get current date and time
        const now = new Date();
        const today = now.toISOString().split("T")[0];

        // If the requested date is in the past, return empty availability
        if (day < today) {
            return res.json({
                washing: {
                    switchPoints: ["00:00:00", "23:59:59"],
                    availability: [[]],
                },
                drying: {
                    switchPoints: ["00:00:00", "23:59:59"],
                    availability: [[]],
                },
            });
        }

        const laundromatCapacity = await db
            .select()
            .from(machines)
            .where(eq(machines.laundromatId, id));

        const laundromatBookingsForDay = await db
            .select()
            .from(bookings)
            .innerJoin(
                machines,
                eq(bookings.machineId, machines.id),
            )
            .where(
                and(
                    eq(machines.laundromatId, id),
                    gte(bookings.start, `${day} 00:00:00`),
                    lt(bookings.start, `${day} 23:59:59`),
                ),
            );

        // Determine starting time
        let startTime = "00:00:00";
        if (day === today) {
            const currentHour = now.getHours();
            startTime = `${currentHour.toString().padStart(2, "0")}:00:00`;
        }

        // Separate machines by type
        const washingMachines = laundromatCapacity.filter((m) =>
            m.type === "washing"
        );
        const dryingMachines = laundromatCapacity.filter((m) =>
            m.type === "drying"
        );

        // Separate bookings by machine type
        const washingBookings = laundromatBookingsForDay.filter(
            (b) => b.machines.type === "washing",
        );
        const dryingBookings = laundromatBookingsForDay.filter(
            (b) => b.machines.type === "drying",
        );

        // Function to calculate switch points and availability for a machine type
        const calculateAvailability = (
            machineList: Machine[],
            bookingList: { bookings: Booking; machines: Machine }[],
        ) => {
            const switchPoints = [startTime];

            for (const booking of bookingList) {
                const bookingStartTime = booking.bookings.start.split(" ")[1];
                const bookingEndTime = booking.bookings.end.split(" ")[1];

                // Only add switch points that are after the start time
                if (
                    bookingStartTime >= startTime &&
                    !switchPoints.includes(bookingStartTime)
                ) {
                    switchPoints.push(bookingStartTime);
                }
                if (
                    bookingEndTime >= startTime &&
                    !switchPoints.includes(bookingEndTime)
                ) {
                    switchPoints.push(bookingEndTime);
                }
            }

            switchPoints.push("23:59:59");
            switchPoints.sort();

            const availability = [];
            for (let i = 0; i < switchPoints.length - 1; i++) {
                const interval_start = `${day} ${switchPoints[i]}`;
                const interval_end = `${day} ${switchPoints[i + 1]}`;

                const bookedMachineIds = bookingList
                    .filter((b) =>
                        !(b.bookings.end <= interval_start ||
                            b.bookings.start >= interval_end)
                    )
                    .map((b) => b.machines.id);

                const availableMachineIds = machineList
                    .filter((m) => !bookedMachineIds.includes(m.id))
                    .map((m) => m.id);

                availability.push(availableMachineIds);
            }

            return { switchPoints, availability };
        };

        const washingData = calculateAvailability(
            washingMachines,
            washingBookings,
        );
        const dryingData = calculateAvailability(
            dryingMachines,
            dryingBookings,
        );

        res.json({
            washing: washingData,
            drying: dryingData,
        });
    } catch (_error) {
        res.status(500).json({
            error: "Failed to fetch available machines for laundromat",
        });
    }
});
