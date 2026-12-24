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
Object.defineProperty(exports, "__esModule", { value: true });
exports.handleCron = void 0;
const scrapeSources_1 = require("../services/scrapeSources");
const getCronSources_1 = require("../services/getCronSources");
const generateDraft_1 = require("../services/generateDraft");
const sendDraft_1 = require("../services/sendDraft");
const handleCron = () => __awaiter(void 0, void 0, void 0, function* () {
    try {
        const cronSources = yield (0, getCronSources_1.getCronSources)();
        const rawStories = yield (0, scrapeSources_1.scrapeSources)(cronSources);
        const rawStoriesString = JSON.stringify(rawStories);
        const draftPost = yield (0, generateDraft_1.generateDraft)(rawStoriesString);
        const result = yield (0, sendDraft_1.sendDraft)(draftPost);
        console.log(result);
    }
    catch (error) {
        console.error(error);
    }
});
exports.handleCron = handleCron;
