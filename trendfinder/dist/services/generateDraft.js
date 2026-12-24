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
exports.generateDraft = generateDraft;
const openai_1 = __importDefault(require("openai"));
const dotenv_1 = __importDefault(require("dotenv"));
dotenv_1.default.config();
/**
 * Generate a post draft based on scraped raw stories.
 * If no items are found, a fallback message is returned.
 */
function generateDraft(rawStories) {
    return __awaiter(this, void 0, void 0, function* () {
        console.log(`Generating a post draft with raw stories (${rawStories.length} characters)...`);
        try {
            const currentDate = new Date().toLocaleDateString();
            const header = `🚀 ${process.env.TREND_TOPIC || "AI and LLM"} trends for ${currentDate}\n\n`;
            // Instantiate the OpenAI client using your OPENAI_API_KEY
            const openai = new openai_1.default({
                apiKey: process.env.OPENAI_API_KEY,
            });
            // Prepare messages with explicit literal types
            const messages = [
                {
                    role: "system",
                    content: "You are a helpful assistant that creates a concise, bullet-pointed draft post based on input stories and tweets. " +
                        "Return strictly valid JSON that has a key 'interestingTweetsOrStories' containing an array of items. " +
                        "Each item should have a 'description' and a 'story_or_tweet_link' key." +
                        (process.env.TREND_FOCUS ? " " + process.env.TREND_FOCUS : ""), // patched
                },
                {
                    role: "user",
                    content: rawStories,
                },
            ];
            // Call the chat completions API using the o3-mini model
            const completion = yield openai.chat.completions.create({
                model: process.env.TREND_MODEL || "o3-mini",
                reasoning_effort: "medium",
                messages,
                store: true,
            });
            const rawJSON = completion.choices[0].message.content;
            if (!rawJSON) {
                console.log("No JSON output returned from OpenAI.");
                return header + "No output.";
            }
            console.log(rawJSON);
            const parsedResponse = JSON.parse(rawJSON);
            // Check for either key and see if we have any content
            const contentArray = parsedResponse.interestingTweetsOrStories || parsedResponse.stories || [];
            if (contentArray.length === 0) {
                return header + "No trending stories or tweets found at this time.";
            }
            // Build the draft post using the content array
            const draft_post = header +
                contentArray
                    .map((item) => `• ${item.description || item.headline}\n  ${item.story_or_tweet_link || item.link}`)
                    .join("\n\n");
            return draft_post;
        }
        catch (error) {
            console.error("Error generating draft post", error);
            return "Error generating draft post.";
        }
    });
}
