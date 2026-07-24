const express = require("express");
const { createItem, listItems, getItem, reserveItem, completeItem, deleteItem } = require("./routes/items");

const app = express();
app.use(express.json());

app.get("/health", (req, res) => res.json({ status: "ok" }));

const itemsRouter = express.Router();
itemsRouter.post("/", createItem);
itemsRouter.get("/", listItems);
itemsRouter.get("/:id", getItem);
itemsRouter.patch("/:id/reserve", reserveItem);
itemsRouter.patch("/:id/complete", completeItem);
itemsRouter.delete("/:id", deleteItem);

app.use("/items", itemsRouter);

const PORT = process.env.PORT || 8000;
if (require.main === module) {
  app.listen(PORT, () => console.log(`Server running on port ${PORT}`));
}

module.exports = app;