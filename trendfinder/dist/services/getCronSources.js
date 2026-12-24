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
exports.getCronSources = getCronSources;
const dotenv_1 = __importDefault(require("dotenv"));
dotenv_1.default.config();
function getCronSources() {
    return __awaiter(this, void 0, void 0, function* () {
        try {
            console.log("Fetching sources...");
            // patched: the list of pages and feeds can be given from outside
            if (process.env.TREND_SOURCES) {
                return process.env.TREND_SOURCES.split("\n").filter(Boolean).map((identifier) => ({ identifier }));
            }
            // Check for required API keys
            const hasXApiKey = !!process.env.X_API_BEARER_TOKEN;
            const hasFirecrawlKey = !!process.env.FIRECRAWL_API_KEY;
            // Define sources based on available API keys
            const sources = [
                ...(hasFirecrawlKey
                    ? [
                        { identifier: "https://www.firecrawl.dev/blog" },
                        { identifier: "https://openai.com/news/" },
                        { identifier: "https://www.anthropic.com/news" },
                        { identifier: "https://news.ycombinator.com/" },
                        {
                            identifier: "https://www.reuters.com/technology/artificial-intelligence/",
                        },
                        { identifier: "https://simonwillison.net/" },
                        { identifier: "https://buttondown.com/ainews/archive/" },
                    ]
                    : []),
                ...(hasXApiKey ? [{ identifier: "https://x.com/skirano" }] : []),
            ];
            // Return the full objects instead of mapping to strings
            return sources;
        }
        catch (error) {
            console.error(error);
            return [];
        }
    });
}
