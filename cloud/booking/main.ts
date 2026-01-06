import { eq } from "drizzle-orm";
import express from "express";

import { db } from "@db/client.ts";
import { bookings, machines, users } from "@db/schema.ts";
import { isMachineAvailable } from "@booking";
import { startBookingWorker } from "./booking-worker.ts";

const PORT = 8001;

const app = express();

const bookingRouter = express.Router();
bookingRouter.use(express.json());

// GET all bookings
bookingRouter.get("/", async (_req, res) => {
    try {
        const allBookings = await db.select().from(bookings);
        res.json(allBookings);
    } catch (_error) {
        res.status(500).json({ error: "Failed to fetch bookings" });
    }
});

// POST create new booking
bookingRouter.post("/", async (req, res) => {
    try {
        const { userId, machineId, startDate, endDate } = req.body;

        if (!userId || !machineId || !startDate || !endDate) {
            return res.status(400).json({ error: "Missing or invalid fields" });
        }

        const startDateJs = new Date(startDate);
        const endDateJs = new Date(endDate);

        if (startDateJs >= endDateJs) {
            return res.status(400).json({
                error: "End date of booking should be after start date",
            });
        }

        // Check that user exists
        const user = await db
            .select()
            .from(users)
            .where(eq(users.id, userId));

        if (user.length === 0) {
            return res.status(404).json({ error: "User not found" });
        }

        // Check that machine exists
        const machine = await db
            .select()
            .from(machines)
            .where(eq(machines.id, machineId));

        if (machine.length === 0) {
            return res.status(404).json({ error: "Machine not found" });
        }

        if (
            !(await isMachineAvailable(machine[0], {
                startingFrom: startDateJs,
                windowEnd: endDateJs,
            }))
        ) {
            return res.status(409).json({
                error: "Machine is not available for booking",
            });
        }

        const result = await db.insert(bookings).values({
            userId,
            machineId,
            start: startDate,
            end: endDate,
        }).$returningId();

        // Fetch the created booking
        const newBooking = await db.select().from(bookings).where(
            eq(bookings.id, result[0].id),
        );

        res.status(201).json(newBooking[0]);
    } catch (_error) {
        console.log(_error);
        res.status(500).json({ error: "Failed to create booking" });
    }
});

// GET booking by id
bookingRouter.get("/:id", async (req, res) => {
    try {
        const id = parseInt(req.params.id);

        const booking = await db.query.bookings.findFirst({
            where: eq(bookings.id, id),
            with: {
                booker: true,
                machine: {
                    with: {
                        laundromat: {
                            columns: {
                                apiKey: false,
                            },
                        },
                    },
                },
            },
        });

        if (!booking) {
            return res.status(404).json({ error: "Booking not found" });
        }

        res.json(booking);
    } catch (error) {
        console.error(error);
        res.status(500).json({ error: "Failed to fetch booking" });
    }
});

//GET all bookings for a specific laundromat
bookingRouter.get("/:laundromatId", async (req, res) => {
    try {
        const laundromatId = parseInt(req.params.laundromatId);
        const bookingsList = await db
            .select()
            .from(bookings)
            .innerJoin(machines, eq(bookings.machineId, machines.id))
            .where(eq(machines.laundromatId, laundromatId));
        res.json(bookingsList);
    } catch (_error) {
        res.status(500).json({ error: "Failed to fetch bookings" });
    }
});

app.use("/api/bookings", bookingRouter);

app.listen(PORT);
console.log(`Booking service running at http://localhost:${PORT}/api`);

startBookingWorker();
