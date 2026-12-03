"""Environmental education categories and topics endpoints."""

from typing import Any, Dict, List

from fastapi import APIRouter

router = APIRouter(prefix="/api/education", tags=["Environmental Education"])

EDUCATION_CATEGORIES: List[Dict[str, Any]] = [
    {
        "slug": "edible-surplus-food",
        "name": "Edible Surplus Food",
        "summary": "Unopened or properly stored leftover ingredients and surplus items that may be redirected before spoiling.",
        "best_practice": "Check storage history and reliable food-safety guidance before consuming or sharing.",
        "compost_note": "Prioritize safe consumption or prevention before composting.",
    },
    {
        "slug": "fruit-and-vegetable-scraps",
        "name": "Fruit and Vegetable Scraps",
        "summary": "Peels, cores, stems, wilted greens, and trimmings from plant-based produce.",
        "best_practice": "Save clean peels or stalks for vegetable stock when appropriate, or compost in aerobic bins.",
        "compost_note": "Well-suited for backyard composting when balanced with dry brown materials.",
    },
    {
        "slug": "cooked-food-waste",
        "name": "Cooked Food Waste",
        "summary": "Prepared meals, grains, sauces, or seasoned leftovers that are no longer wanted or safe to serve.",
        "best_practice": "Plan smaller portions and refrigerate leftovers promptly in shallow containers.",
        "compost_note": "Oils, sauces, and cooked dishes can attract pests in ordinary home compost; check municipal organics rules.",
    },
    {
        "slug": "spoiled-or-questionable-food",
        "name": "Spoiled or Questionable Food",
        "summary": "Moldy, discolored, foul-smelling, or temperature-abused food items.",
        "best_practice": "Do not taste-test or consume questionable food; discard safely according to local waste guidance.",
        "compost_note": "Avoid adding heavily diseased plants or unknown spoiled animal products to home compost.",
    },
    {
        "slug": "dairy-and-animal-based-food-waste",
        "name": "Dairy and Animal-Based Food Waste",
        "summary": "Milk, cheese, yogurt, meat, poultry, fish, and egg-rich waste.",
        "best_practice": "Track use-by dates closely and freeze surplus portions early if safe.",
        "compost_note": "Meat and dairy are generally unsuitable for standard backyard compost bins due to odors and pests.",
    },
    {
        "slug": "food-packaging",
        "name": "Food Packaging",
        "summary": "Containers, jars, cans, cartons, wrappers, and films used to hold or protect food.",
        "best_practice": "Empty and lightly rinse containers so food residue does not contaminate recyclables.",
        "compost_note": "Only certified compostable items belong in composting systems that explicitly accept them.",
    },
    {
        "slug": "mixed-waste",
        "name": "Mixed Waste",
        "summary": "Combinations of food residue and packaging or multiple material streams together.",
        "best_practice": "Separate clean packaging from organic waste before sorting into appropriate streams.",
        "compost_note": "Remove plastics, foils, stickers, and non-organic liners prior to composting.",
    },
    {
        "slug": "unknown-or-uncertain-waste",
        "name": "Unknown or Uncertain Waste",
        "summary": "Blurry, obscured, or ambiguous items where visual inspection alone cannot verify composition.",
        "best_practice": "Retake a well-lit photo with the item separated, or verify packaging labels manually.",
        "compost_note": "Do not compost unidentified materials until confirmed organic and free of contaminants.",
    },
]

EDUCATION_TOPICS: List[Dict[str, Any]] = [
    {
        "id": "understanding-food-waste",
        "title": "Understanding Food Waste",
        "subtitle": "Why separating and preventing food waste matters for households and ecosystems",
        "key_points": [
            "Food waste occurs across production, distribution, retail, and household kitchens, often from over-purchasing, improper storage, or confusion over date labels.",
            "When organic food scraps break down without oxygen in landfills, they generate methane—a potent greenhouse gas—whereas source reduction and aerobic composting reduce emissions.",
            "According to the Food and Agriculture Organization (FAO) and UNEP Food Waste Index reports, a substantial share of global food produced is lost or wasted along the supply chain and in households.",
        ],
        "practical_actions": [
            "Audit what gets thrown away in your kitchen for one week before changing shopping quantities.",
            "Separate food scraps from dry packaging so neither stream contaminates the other.",
        ],
    },
    {
        "id": "food-waste-prevention",
        "title": "Food Waste Prevention",
        "subtitle": "Stopping waste before it enters the bin",
        "key_points": [
            "Source prevention sits at the top of the EPA Food Recovery Hierarchy because avoiding unnecessary waste saves both the food and the water, energy, and packaging used to produce it.",
            "Check your refrigerator and pantry before shopping and build meals around perishable ingredients already on hand.",
            "Understand date labels: 'Best if Used By' generally refers to peak quality, whereas 'Use By' or safety guidance should be followed strictly for perishable foods.",
        ],
        "practical_actions": [
            "Create a 'Use First' bin in your fridge for produce and leftovers nearing the end of their freshness window.",
            "Freeze excess bread, ripe fruit, or portioned cooked grains before spoilage begins.",
        ],
    },
    {
        "id": "food-storage-awareness",
        "title": "Food Storage Awareness",
        "subtitle": "Simple storage habits that extend freshness safely",
        "key_points": [
            "Maintain refrigerator temperatures at or below 4°C (40°F) to slow bacterial growth on perishable foods.",
            "Keep ethylene-producing fruits (such as apples and bananas) separate from ethylene-sensitive vegetables (such as leafy greens and broccoli) to prevent premature wilting.",
            "Store herbs upright with stems trimmed in a jar with water or wrapped lightly in a damp towel inside a breathable container.",
        ],
        "practical_actions": [
            "Label leftovers with the preparation date before placing them in the fridge or freezer.",
            "Wash berries and delicate greens right before eating rather than days in advance, so excess moisture does not accelerate mold.",
        ],
    },
    {
        "id": "composting-basics",
        "title": "Composting Basics",
        "subtitle": "Turning suitable plant scraps into nutrient-rich soil amendment",
        "key_points": [
            "Healthy home compost balances 'greens' (nitrogen-rich fruit and vegetable scraps, coffee grounds) with 'browns' (carbon-rich dry leaves, shredded plain cardboard, untreated sawdust).",
            "Standard backyard compost piles typically exclude meat, dairy, fats, cooking oils, and heavily seasoned cooked dishes because they decompose slowly, create odors, and attract pests.",
            "Keep compost lightly damp like a wrung-out sponge and turn it periodically to maintain airflow and prevent anaerobic odors.",
        ],
        "practical_actions": [
            "Keep a covered countertop scrap caddy lined or paired with dry brown material for easy kitchen sorting.",
            "Check whether your municipality offers industrial organics collection if you generate cooked, dairy, or meat scraps.",
        ],
    },
    {
        "id": "recycling-basics",
        "title": "Recycling Basics",
        "subtitle": "Keeping food packaging clean and correctly sorted",
        "key_points": [
            "Food residue on plastic tubs, glass jars, or aluminum cans can contaminate entire batches of paper and recyclables at sorting facilities.",
            "Local recycling acceptance varies widely by municipality, especially for flexible plastic films, multilayer pouches, and coated paper cups.",
            "Never rely on assumptions—always verify accepted materials through your local waste authority.",
        ],
        "practical_actions": [
            "Empty, scrape, and lightly rinse food jars, cans, and rigid containers before placing them in recycling.",
            "Flatten clean cardboard boxes to save bin space and keep them dry.",
        ],
    },
    {
        "id": "responsible-disposal",
        "title": "Responsible Disposal",
        "subtitle": "Handling spoiled, mixed, or non-recyclable waste safely",
        "key_points": [
            "When food is visibly moldy, spoiled, or of unknown temperature history, prioritize health and safety—do not risk foodborne illness.",
            "Bag or seal spoiled food waste securely before general waste disposal to minimize odors and pest attraction.",
            "Avoid pouring cooking oils or fats down kitchen drains, where they solidify and cause pipe blockages; let small amounts cool and dispose of them responsibly or check local oil collection points.",
        ],
        "practical_actions": [
            "Wipe greasy pans with a paper towel before washing so fats stay out of household plumbing.",
            "Separate removable recyclable lids or clean sleeves from soiled packaging whenever safe to do so.",
        ],
    },
    {
        "id": "sustainable-daily-habits",
        "title": "Sustainable Daily Habits",
        "subtitle": "Small, repeatable routines that compound over time",
        "key_points": [
            "Pair meal planning with smaller, flexible grocery trips when buying highly perishable produce.",
            "Repurpose safe kitchen trimmings—such as clean carrot tops, onion skins, and celery ends—into homemade broth before composting the strained solids.",
            "Track confirmed actions rather than intentions so you can see which habits stick and where waste still occurs.",
        ],
        "practical_actions": [
            "Use EcoSort AI whenever you are unsure how to separate mixed food waste and packaging.",
            "Confirm completed actions on your results page to measure real progress on your EcoScore.",
        ],
    },
]


@router.get("/categories")
def get_education_categories() -> Dict[str, Any]:
    """Return all standard EcoSort AI waste categories and guidance."""
    return {"categories": EDUCATION_CATEGORIES, "total": len(EDUCATION_CATEGORIES)}


@router.get("/topics")
def get_education_topics() -> Dict[str, Any]:
    """Return structured environmental education topics."""
    return {"topics": EDUCATION_TOPICS, "total": len(EDUCATION_TOPICS)}
