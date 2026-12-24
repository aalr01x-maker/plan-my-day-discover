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
exports.sendDraft = sendDraft;
const axios_1 = __importDefault(require("axios"));
const dotenv_1 = __importDefault(require("dotenv"));
dotenv_1.default.config();
function sendDraftToDiscord(draft_post) {
    return __awaiter(this, void 0, void 0, function* () {
        try {
            const response = yield axios_1.default.post(process.env.DISCORD_WEBHOOK_URL || '', {
                content: draft_post,
                flags: 4 // SUPPRESS_EMBEDS
            }, {
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            return `Success sending draft to Discord webhook at ${new Date().toISOString()}`;
        }
        catch (error) {
            console.log('Error sending draft to Discord webhook');
            console.error(error);
            throw error;
        }
    });
}
function sendDraftToSlack(draft_post) {
    return __awaiter(this, void 0, void 0, function* () {
        try {
            const response = yield axios_1.default.post(process.env.SLACK_WEBHOOK_URL || '', {
                text: draft_post,
            }, {
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            return `Success sending draft to webhook at ${new Date().toISOString()}`;
        }
        catch (error) {
            console.log('error sending draft to webhook');
            console.log(error);
        }
    });
}
function sendDraft(draft_post) {
    return __awaiter(this, void 0, void 0, function* () {
        var _a;
        const notificationDriver = (_a = process.env.NOTIFICATION_DRIVER) === null || _a === void 0 ? void 0 : _a.toLowerCase();
        switch (notificationDriver) {
            case 'slack':
                return sendDraftToSlack(draft_post);
            case 'discord':
                return sendDraftToDiscord(draft_post);
            default:
                throw new Error(`Unsupported notification driver: ${notificationDriver}`);
        }
    });
}
