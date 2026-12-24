"use strict";
var __awaiter = (this && this.__awaiter) || function (thisArg, _arguments, P, generator) {
    function adopt(value) { return value instanceof P ? value : new P(function (resolve) { resolve(value); }); }
    return new (P || (P = Promise))(function (resolve, reject) {
        function fulfilled(value) { try { step(generator.next(value)); } catch (e) { reject(e); } }
        function rejected(value) { try { step(generator["throw"](value)); } catch (e) { reject(e); } }
        function step(result) { result.done ? resolve(result.value) : adopt(result.value).then(fulfilled, rejected); }
        step((generator = generator.apply(thisArg, _arguments || [])).next());
    });
};
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.scrapeSources = scrapeSources;
const firecrawl_js_1 = __importDefault(require("@mendable/firecrawl-js"));
const dotenv_1 = __importDefault(require("dotenv"));
// Removed Together import
const zod_1 = require("zod");
// Removed zodToJsonSchema import since we no longer enforce JSON output via Together
dotenv_1.default.config();
// Initialize Firecrawl
const app = new firecrawl_js_1.default(Object.assign({ apiKey: process.env.FIRECRAWL_API_KEY }, (process.env.FIRECRAWL_API_URL ? { apiUrl: process.env.FIRECRAWL_API_URL } : {})));
const TOPIC = process.env.TREND_TOPIC || "AI or LLM"; // patched
// 1. Define the schema for our expected JSON
const StorySchema = zod_1.z.object({
    headline: zod_1.z.string().describe("Story or post headline"),
    link: zod_1.z.string().describe("A link to the post or story"),
    date_posted: zod_1.z.string().describe("The date the story or post was published"),
});
const StoriesSchema = zod_1.z.object({
    stories: zod_1.z
        .array(StorySchema)
        .describe(`A list of today's ${TOPIC}-related stories`),
});
/**
 * Scrape sources using Firecrawl (for non-Twitter URLs) and the Twitter API.
 * Returns a combined array of story objects.
 */
function scrapeSources(sources) {
    return __awaiter(this, void 0, void 0, function* () {
        var _a;
        // Explicitly type the stories array so it is Story[]
        const combinedText = { stories: [] };
        // Configure toggles for scrapers
        const useScrape = true;
        const useTwitter = true;
        const tweetStartTime = new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString();
        for (const sourceObj of sources) {
            const source = sourceObj.identifier;
            // --- 1) Handle Twitter/X sources ---
            if (/^https:\/\/(www\.)?x\.com\//.test(source)) {
                if (useTwitter) {
                    const usernameMatch = source.match(/x\.com\/([^\/]+)/);
                    if (!usernameMatch)
                        continue;
                    const username = usernameMatch[1];
                    // Construct the query and API URL
                    const query = `from:${username} has:media -is:retweet -is:reply`;
                    const encodedQuery = encodeURIComponent(query);
                    const encodedStartTime = encodeURIComponent(tweetStartTime);
                    const apiUrl = `https://api.x.com/2/tweets/search/recent?query=${encodedQuery}&max_results=10&start_time=${encodedStartTime}`;
                    try {
                        const response = yield fetch(apiUrl, {
                            headers: {
                                Authorization: `Bearer ${process.env.X_API_BEARER_TOKEN}`,
                            },
                        });
                        if (!response.ok) {
                            throw new Error(`Failed to fetch tweets for ${username}: ${response.statusText}`);
                        }
                        const tweets = yield response.json();
                        if (((_a = tweets.meta) === null || _a === void 0 ? void 0 : _a.result_count) === 0) {
                            console.log(`No tweets found for username ${username}.`);
                        }
                        else if (Array.isArray(tweets.data)) {
                            console.log(`Tweets found from username ${username}`);
                            const stories = tweets.data.map((tweet) => ({
                                headline: tweet.text,
                                link: `https://x.com/i/status/${tweet.id}`,
                                date_posted: tweetStartTime,
                            }));
                            combinedText.stories.push(...stories);
                        }
                        else {
                            console.error("Expected tweets.data to be an array:", tweets.data);
                        }
                    }
                    catch (error) {
                        console.error(`Error fetching tweets for ${username}:`, error);
                    }
                }
            }
            // --- 2) Handle all other sources with Firecrawl ---
            else {
                if (useScrape) {
                    const currentDate = new Date().toLocaleDateString();
                    const promptForFirecrawl = `
Return only today's ${TOPIC} related story or post headlines and links in JSON format from the page content. 
They must be posted today, ${currentDate}. The format should be:
{
  "stories": [
    {
      "headline": "headline1",
      "link": "link1",
      "date_posted": "YYYY-MM-DD"
    },
    ...
  ]
}
If there are no ${TOPIC} stories from today, return {"stories": []}.

The source link is ${source}. 
If a story link is not absolute, prepend ${source} to make it absolute. 
Return only pure JSON in the specified format (no extra text, no markdown, no \`\`\`).
        `;
                    try {
                        const scrapeResult = yield app.extract([source], {
                            prompt: promptForFirecrawl,
                            schema: StoriesSchema,
                        });
                        if (!scrapeResult.success) {
                            throw new Error(`Failed to scrape: ${scrapeResult.error}`);
                        }
                        // Cast the result to our expected type
                        const todayStories = scrapeResult.data;
                        if (!todayStories || !todayStories.stories) {
                            console.error(`Scraped data from ${source} does not have a "stories" key.`, todayStories);
                            continue;
                        }
                        console.log(`Found ${todayStories.stories.length} stories from ${source}`);
                        combinedText.stories.push(...todayStories.stories);
                    }
                    catch (error) {
                        if (error.statusCode === 429) {
                            console.error(`Rate limit exceeded for ${source}. Skipping this source.`);
                        }
                        else {
                            console.error(`Error scraping source ${source}:`, error);
                        }
                    }
                }
            }
        }
        console.log("Combined Stories:", combinedText.stories);
        return combinedText.stories;
    });
}
