import { eq, sql } from "drizzle-orm";
import express from "express";

import { db } from "@db/client.ts";
import { bookings, users } from "@db/schema.ts";
import { getMachineActiveBooking, getMachineOngoingBooking } from "@booking";

const PORT = 8100;

const app = express();
app.use(express.json());

type CycleNotificationData = {
    id: string;
    type: string;
    working: boolean;
};

app.post("/events/cycle", async (req, res) => {
    try {
        console.log("GOT EVENT");
        const data: CycleNotificationData[] = req.body.data;

        if (!data || data.length === 0) {
            console.error("Received empty data from Fiware");
            return res.status(400).json({ error: "Empty data" });
        }

        const splitId = data[0].id.split("_");
        const machineId = parseInt(splitId.at(splitId.length - 1) ?? "NaN");

        if (isNaN(machineId)) {
            console.error("Error while parsing machine ID from Fiware");
            return res.status(400).json({
                error: "Error while parsing machine id",
            });
        }

        const working = data[0].working;

        // Maybe this should be in the transaction?
        const booking = working
            ? await getMachineActiveBooking(machineId)
            : await getMachineOngoingBooking(machineId);
        if (booking === undefined) {
            console.error("Cycle started with no active booking");
            return res.status(404).json({ error: "No active booking" });
        }

        await db.transaction(async (tx) => {
            await tx
                .update(bookings)
                .set({ state: working ? "ongoing" : "completed" })
                .where(eq(bookings.id, booking.id));

            if (booking.userId && !working) {
                await tx
                    .update(users)
                    .set({
                        score: sql`LEAST(${users.score} + 1, 50)`,
                    })
                    .where(eq(users.id, booking.userId));
            }
        });

        return res.json({ ok: "Bookings updated" });
    } catch (error) {
        console.error(error);
        return res
            .status(500)
            .json({ error: "Error while receiving update on machine cycle" });
    }
});

app.listen(
    PORT,
    () =>
        console.log(
            `Subscription handlers service running at http://localhost:${PORT}`,
        ),
);
